import http.cookiejar
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, date, datetime, timedelta

from django.core.management.base import BaseCommand
from django.db.models import Max

from google_trends.models import Interest
from youtube.models import Video

TRENDS = "https://trends.google.com/trends/"


class Command(BaseCommand):
    help = "Weekly US search interest (5 years) for brands found in videos; refreshes terms older than a week."

    def handle(self, **opts):
        # shortcut: unofficial endpoints (no API exists); if Google changes them this breaks loudly
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        opener.addheaders = [("User-Agent", "Mozilla/5.0")]
        try:
            opener.open(TRENDS + "explore?geo=US")
        except urllib.error.HTTPError:
            pass  # answers 429 but still sets the NID cookie, without which every API call is 429

        def get(path, **params):
            with opener.open(TRENDS + "api/" + path + "?" + urllib.parse.urlencode({"hl": "en-US", "tz": 0, **params})) as r:
                body = r.read().decode()
            return json.loads(body[body.index("{"):])  # strips the )]}' guard

        fresh = date.today() - timedelta(days=7)
        done = dict(Interest.objects.values_list("term").annotate(Max("week")))
        terms = [t for t in Video.objects.exclude(main_brand="").values_list("main_brand", flat=True).distinct()
                 if done.get(t, date.min) < fresh]
        for n, term in enumerate(terms, 1):
            try:
                req = {"comparisonItem": [{"keyword": term, "geo": "US", "time": "today 5-y"}], "category": 0, "property": ""}
                widget = next(w for w in get("explore", req=json.dumps(req))["widgets"] if w["id"] == "TIMESERIES")
                points = get("widgetdata/multiline", req=json.dumps(widget["request"]), token=widget["token"])["default"]["timelineData"]
            except urllib.error.HTTPError as e:
                self.stdout.write(f"stopped at {term!r}: {e}")  # 429: rate limited, next run continues
                return
            # Google weeks start on Sunday; stored on the Monday like Video.week
            Interest.objects.bulk_create(
                [Interest(term=term, week=datetime.fromtimestamp(int(p["time"]), UTC).date() + timedelta(days=1),
                          value=p["value"][0]) for p in points],
                update_conflicts=True, unique_fields=["term", "week"], update_fields=["value"])
            self.stdout.write(f"{n}/{len(terms)} {term}: {len(points)} weeks")
            time.sleep(10)
