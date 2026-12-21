"""Fetch transcripts for stored videos that don't have one yet (English if available, else the first listed).

Not the Data API (its captions endpoint only serves your own videos): scrapes YouTube, no quota but may be IP-blocked.
Only the player API answer and the caption text are downloaded, never the watch page or the video.
--threads N needs a rotating proxy in TRANSCRIPT_PROXY (a new IP per request): a blocked video is retried, not the end.
"""
import os
import time
from concurrent.futures import ThreadPoolExecutor

import requests

from django.core.management.base import BaseCommand
from django.db import connection
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._transcripts import TranscriptListFetcher
from youtube_transcript_api.proxies import GenericProxyConfig
from youtube_transcript_api._errors import (AgeRestricted, InvalidVideoId, NoTranscriptFound, RequestBlocked, TranscriptsDisabled,
                                            VideoUnavailable, YouTubeRequestFailed)

from youtube.models import Video

# The library loads the ~330 KB watch page only to read the player API key, which is public and fixed: skip it
# (~10x less proxy data). shortcut: breaks if YouTube rotates the key; then drop this line.
TranscriptListFetcher._fetch_video_html = lambda self, video_id: '"INNERTUBE_API_KEY": "AIzaSyAO_FJ2SlqU8Q4STEHLGCilw_Y9_11qcW8"'


class Command(BaseCommand):
    help = "Fill Video.transcript for videos not fetched yet"

    def add_arguments(self, parser):
        parser.add_argument("--min-views", type=int, default=0)
        parser.add_argument("--threads", type=int, default=1)

    def handle(self, min_views, threads, **_):
        proxy = os.environ.get("TRANSCRIPT_PROXY")  # the vpn service, so YouTube blocks a VPN address, not the home one
        todo = Video.objects.filter(transcript__isnull=True, views__gte=min_views)
        todo = list(todo.order_by("-views") if threads > 1 else todo.order_by("-week", "-views"))

        def fetch(v):
            api = YouTubeTranscriptApi(proxy_config=GenericProxyConfig(http_url=proxy, https_url=proxy) if proxy else None)
            try:
                for attempt in range(6 if threads > 1 else 1):   # ~1 in 3 proxy IPs passes YouTube's bot check
                    try:
                        tl = api.list(v.video_id)
                        try:
                            t = tl.find_transcript(["en"])
                        except NoTranscriptFound:
                            t = next(iter(tl))
                        v.transcript, v.transcript_lang = " ".join(s.text for s in t.fetch()).replace("\x00", ""), t.language_code   # Postgres rejects NUL
                        break
                    except (RequestBlocked, YouTubeRequestFailed, requests.RequestException) as e:   # blocked IP or proxy hiccup
                        if threads == 1:
                            raise
                        self.stderr.write(f"{v.video_id}: {type(e).__name__}, attempt {attempt + 1}")
                    except (TranscriptsDisabled, NoTranscriptFound, VideoUnavailable, AgeRestricted, InvalidVideoId, StopIteration):
                        v.transcript = ""  # disabled, none, gone or age-restricted: don't retry
                        break
                    except Exception as e:  # YouTube-side change, parse or network error: stays null, retried next run
                        self.stderr.write(f"{v.video_id}: {type(e).__name__}: {e}"[:300])
                        return
                else:
                    return  # blocked on every IP: stays null, retried next run
                Video.objects.filter(pk=v.pk).update(transcript=v.transcript, transcript_lang=v.transcript_lang)   # no error if deleted meanwhile
                self.stdout.write(f"{v.video_id}: {v.transcript_lang or '-'} {len(v.transcript)} chars")
            finally:
                if threads > 1:
                    connection.close()  # one DB connection per worker thread otherwise

        if threads > 1:
            with ThreadPoolExecutor(threads) as pool:
                list(pool.map(fetch, todo))
            return
        for v in todo:
            try:
                fetch(v)
            except (RequestBlocked, YouTubeRequestFailed, requests.RequestException) as e:
                self.stderr.write(f"stopped at {v.video_id}: {type(e).__name__}")
                return
            time.sleep(10)  # stay under YouTube's rate limit; when blocked anyway the service retries after its 4h sleep
