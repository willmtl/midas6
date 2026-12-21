"""Store the most-viewed videos published in each past week (YouTube Data API v3).

Skips weeks already stored, so re-run daily until the free quota (10k units, ~99 weeks) covers all weeks.
"""
import urllib.error
from datetime import datetime, time, timedelta, timezone

from django.core.management.base import BaseCommand

from youtube.api import MUSIC, get, is_music
from youtube.models import Video


def iso(d):
    return datetime.combine(d, time(), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Command(BaseCommand):
    help = "Fetch the top 50 videos of each complete week minus music videos, newest week first"

    def add_arguments(self, parser):
        parser.add_argument("--weeks", type=int, default=520)

    def handle(self, weeks, **_):
        today = datetime.now(timezone.utc).date()
        this_monday = today - timedelta(days=today.weekday())
        # weeks this command stored: trending/Kaggle videos (all with a Trending row) are not that week's top 50
        done = set(Video.objects.filter(trending__isnull=True).values_list("week", flat=True).distinct())
        for i in range(1, weeks + 1):
            week = this_monday - timedelta(weeks=i)
            if week in done:
                continue
            try:
                # search.list costs 100 units, videos.list 1
                ids = [it["id"]["videoId"] for it in get(
                    "search", part="id", type="video", order="viewCount", maxResults=50,
                    publishedAfter=iso(week), publishedBefore=iso(week + timedelta(weeks=1)))["items"]]
                items = get("videos", part="snippet,statistics", id=",".join(ids))["items"] if ids else []
            except urllib.error.HTTPError as e:
                self.stderr.write(f"stopped at week {week}: HTTP {e.code} {e.read().decode()[:300]}")
                return
            items = [v for v in items if v["snippet"].get("categoryId") != MUSIC and not is_music(v["snippet"]["title"], v["snippet"]["channelTitle"])]
            for v in items:
                s = v["snippet"]
                Video.objects.update_or_create(video_id=v["id"], defaults=dict(
                    week=week, published_at=s["publishedAt"], title=s["title"], description=s["description"], channel=s["channelTitle"], tags="|".join(s.get("tags", [])),
                    views=int(v["statistics"].get("viewCount", 0))))
            self.stdout.write(f"{week}: {len(items)} videos")
