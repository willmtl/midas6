import json
import time
import urllib.error
from datetime import UTC, date, datetime, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import F, Max
from django.db.models.functions import Round

from google_trends import api
from google_trends.models import Interest, QueryBrand
from youtube.models import Video

class Command(BaseCommand):
    help = "Weekly US search interest (5 years) for brands found in videos and searches; refreshes terms older than a week."

    def handle(self, **opts):
        get = api.client()
        fresh = date.today() - timedelta(days=12)  # newest complete week is stored on a Monday 6-12 days ago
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
            # Google weeks start on Sunday; stored on the Monday like Video.week
            new = {datetime.fromtimestamp(int(p["time"]), UTC).date() + timedelta(days=1): p["value"][0] for p in points
                   if not p.get("isPartial")}  # current week: incomplete, stored once complete on a later run
            with transaction.atomic():
                if new:
                    # each fetch is 0-100 of its own window's peak: put weeks older than it on the new scale via the overlap
                    old = dict(Interest.objects.filter(term=term, week__in=new).values_list("week", "value"))
                    if sum(old.values()):
                        Interest.objects.filter(term=term, week__lt=min(new)).update(
                            value=Round(F("value") * (sum(new[w] for w in old) / sum(old.values()))))
                Interest.objects.bulk_create([Interest(term=term, week=w, value=v) for w, v in new.items()],
                                             update_conflicts=True, unique_fields=["term", "week"], update_fields=["value"])
            self.stdout.write(f"{n}/{len(terms)} {term}: {len(points)} weeks")
            time.sleep(10)
