"""Fetch transcripts for stored videos that don't have one yet (English if available, else the first listed).

Not the Data API (its captions endpoint only serves your own videos): scrapes YouTube, no quota but may be IP-blocked.
"""
import os
import time

from django.core.management.base import BaseCommand
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api.proxies import GenericProxyConfig
from youtube_transcript_api._errors import CouldNotRetrieveTranscript, NoTranscriptFound, RequestBlocked, YouTubeRequestFailed

from youtube.models import Video


class Command(BaseCommand):
    help = "Fill Video.transcript for videos not fetched yet"

    def handle(self, **_):
        proxy = os.environ.get("TRANSCRIPT_PROXY")  # the vpn service, so YouTube blocks a VPN address, not the home one
        api = YouTubeTranscriptApi(proxy_config=GenericProxyConfig(http_url=proxy, https_url=proxy) if proxy else None)
        for v in Video.objects.filter(transcript__isnull=True).order_by("-week", "-views"):
            try:
                tl = api.list(v.video_id)
                try:
                    t = tl.find_transcript(["en"])
                except NoTranscriptFound:
                    t = next(iter(tl))
                v.transcript, v.transcript_lang = " ".join(s.text for s in t.fetch()), t.language_code
            except (RequestBlocked, YouTubeRequestFailed) as e:
                self.stderr.write(f"stopped at {v.video_id}: {type(e).__name__}")
                return
            except (CouldNotRetrieveTranscript, StopIteration):
                v.transcript = ""  # disabled, none, private or age-restricted: don't retry
            v.save(update_fields=["transcript", "transcript_lang"])
            self.stdout.write(f"{v.video_id}: {v.transcript_lang or '-'} {len(v.transcript)} chars")
            time.sleep(10)  # stay under YouTube's rate limit; when blocked anyway the service retries after its 4h sleep
