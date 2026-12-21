import json
import time
import urllib.error
from datetime import UTC, date, datetime, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Max

from google_trends import api
from google_trends.models import Interest, QueryBrand
from youtube.models import Video

class Command(BaseCommand):
    help = "Weekly US search interest (5 years) for brands found in videos and searches; refreshes terms older than a week."

    def handle(self, **opts):
        get = api.client()
        fresh = date.today() - timedelta(days=7)
        done = dict(Interest.objects.values_list("term").annotate(Max("week")))
        brands = (set(Video.objects.exclude(main_brand="").values_list("main_brand", flat=True))
                  | set(QueryBrand.objects.exclude(brand="").values_list("brand", flat=True)))
        terms = sorted(t for t in brands if done.get(t, date.min) < fresh)
        for n, term in enumerate(terms, 1):
            try:
                widget = api.widgets(get, term, "today 5-y")["TIMESERIES"]
                points = get("widgetdata/multiline", req=json.dumps(widget["request"]), token=widget["token"])["default"]["timelineData"]
            except urllib.error.HTTPError as e:
                self.stdout.write(f"stopped at {term!r}: {e}")  # 429: rate limited, next run continues
                return
            # Google weeks start on Sunday; stored on the Monday like Video.week. Each fetch rescales the series to
            # its own max, so older weeks of an earlier fetch are on another scale: replace the term's whole series
            with transaction.atomic():
                Interest.objects.filter(term=term).delete()
                Interest.objects.bulk_create(
                    [Interest(term=term, week=datetime.fromtimestamp(int(p["time"]), UTC).date() + timedelta(days=1),
                              value=p["value"][0]) for p in points])
            self.stdout.write(f"{n}/{len(terms)} {term}: {len(points)} weeks")
            time.sleep(10)
