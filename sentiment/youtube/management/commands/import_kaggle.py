"""Import a Kaggle YouTube trending dataset zip without extracting it.

Supports datasnaek/youtube-new (2017-11..2018-06) and rsrishav/youtube-trending-video-dataset (2020-08..now, daily).
Download: curl -L -o data/<name>.zip https://www.kaggle.com/api/v1/datasets/download/<owner>/<dataset>
"""
import csv, io, zipfile
from datetime import datetime, timedelta

from django.core.management.base import BaseCommand

from youtube.api import MUSIC, is_music
from youtube.management.commands.trending import REGIONS
from youtube.models import Trending, Video

csv.field_size_limit(10**8)


def trending_date(s):
    # datasnaek: "17.14.11" (yy.dd.mm); rsrishav: "2020-08-12T00:00:00Z"
    return datetime.strptime(s, "%y.%d.%m").date() if len(s) == 8 else datetime.fromisoformat(s).date()


class Command(BaseCommand):
    help = "Import each REGIONS <REGION>...csv in a Kaggle trending zip (music excluded)"

    def add_arguments(self, parser):
        parser.add_argument("zip")

    def handle(self, zip, **_):
        zf = zipfile.ZipFile(zip)
        for name in sorted(n for n in zf.namelist() if n.endswith(".csv") and n[:2] in REGIONS):
            region, videos, rows = name[:2], {}, set()
            with zf.open(name) as fh:
                for r in csv.DictReader(io.TextIOWrapper(fh, encoding="utf-8", errors="replace")):
                    vid = r["video_id"]
                    if len(vid) != 11 or (r.get("category_id") or r.get("categoryId")) == MUSIC or is_music(
                            r["title"], r.get("channel_title") or r["channelTitle"]):
                        continue  # malformed ids (e.g. "#NAME?") and music
                    published = datetime.fromisoformat(r.get("publish_time") or r["publishedAt"])
                    views = int(r.get("views") or r.get("view_count") or 0)
                    rows.add((vid, trending_date(r["trending_date"]), views))
                    if vid not in videos or views >= videos[vid].views:  # keep the latest row's data
                        desc = r["description"]
                        videos[vid] = Video(
                            video_id=vid, week=published.date() - timedelta(days=published.weekday()),
                            published_at=published, title=r["title"], channel=r.get("channel_title") or r["channelTitle"],
                            description=desc.replace("\\n", "\n") if "publish_time" in r else desc, views=views,
                            tags="" if r["tags"].lower() == "[none]" else r["tags"].replace('"', ""))
            Video.objects.bulk_create(videos.values(), batch_size=2000, update_conflicts=True, unique_fields=["video_id"],
                                      update_fields=["title", "description", "channel", "views", "tags"])
            Trending.objects.bulk_create(
                (Trending(video_id=v, region=region, date=d, views=n) for v, d, n in rows),
                batch_size=5000, ignore_conflicts=True)
            self.stdout.write(f"{name}: {len(videos)} videos, {len(rows)} trending rows")
