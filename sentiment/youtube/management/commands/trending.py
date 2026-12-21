"""Snapshot today's trending list (videos.list chart=mostPopular, 1 quota unit per 50 videos) for each region."""
from datetime import datetime, timedelta, timezone

from django.core.management.base import BaseCommand

from youtube.api import MUSIC, get, is_music
from youtube.models import Trending, Video

REGIONS = ["US"]  # add country codes here (also limits import_kaggle)


class Command(BaseCommand):
    help = "Store today's trending videos (minus music) for each region"

    def handle(self, **_):
        today = datetime.now(timezone.utc).date()
        for region in REGIONS:
            n, page = 0, ""
            while True:
                r = get("videos", part="snippet,statistics", chart="mostPopular", regionCode=region,
                        maxResults=50, pageToken=page)
                for v in r["items"]:
                    s = v["snippet"]
                    if s.get("categoryId") == MUSIC or is_music(s["title"], s["channelTitle"]):
                        continue
                    published = datetime.fromisoformat(s["publishedAt"])
                    views = int(v["statistics"].get("viewCount", 0))
                    video, _ = Video.objects.update_or_create(video_id=v["id"], defaults=dict(
                        week=published.date() - timedelta(days=published.weekday()), published_at=published,
                        title=s["title"], description=s.get("description", ""), channel=s["channelTitle"], views=views,
                        tags="|".join(s.get("tags", []))))
                    Trending.objects.update_or_create(video=video, region=region, date=today, defaults=dict(views=views))
                    n += 1
                page = r.get("nextPageToken")
                if not page:
                    break
            self.stdout.write(f"{region}: {n} videos")
