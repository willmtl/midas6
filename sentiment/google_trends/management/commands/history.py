import json
import time
import urllib.error
from datetime import date, timedelta

from django.core.management.base import BaseCommand

from google_trends import api
from google_trends.models import WeekQuery

# 0 = all searches; the rest let brands that never reach the national top 25 show up in their niche
CATEGORIES = {0: "All", 44: "Beauty & Fitness", 71: "Food & Drink", 276: "Restaurants", 18: "Shopping", 68: "Apparel",
              432: "Toys", 8: "Games", 47: "Autos & Vehicles", 5: "Computers & Electronics", 78: "Consumer Electronics",
              382: "Mobile & Wireless", 11: "Home & Garden", 45: "Health", 7: "Finance", 13: "Internet & Telecom",
              67: "Travel", 20: "Sports", 3: "Arts & Entertainment", 66: "Pets & Animals", 12: "Business & Industrial"}


class Command(BaseCommand):
    help = "Top and rising US searches per week and category, newest first, back to 2004; skips ones already stored."

    def handle(self, **opts):
        get = api.client()
        done = set(WeekQuery.objects.values_list("week", "category").distinct())
        monday = date.today() - timedelta(days=date.today().weekday() + 7)  # last complete week
        weeks = []
        while monday >= date(2004, 1, 5):
            weeks += [(monday, c) for c in CATEGORIES if (monday, c) not in done]
            monday -= timedelta(weeks=1)
        for n, (week, cat) in enumerate(weeks, 1):
            try:
                w = api.widgets(get, "", f"{week} {week + timedelta(days=6)}", cat)["RELATED_QUERIES"]
                lists = get("widgetdata/relatedsearches", req=json.dumps(w["request"]), token=w["token"])["default"]["rankedList"]
            except urllib.error.HTTPError as e:
                self.stdout.write(f"stopped at {week} {CATEGORIES[cat]}: {e}")  # 429: rate limited, next run continues
                return
            rows = [WeekQuery(week=week, category=cat, list=name, query=k["query"], value=k["value"])
                    for name, l in zip(["top", "rising"], lists) for k in l["rankedKeyword"]]
            rows = rows or [WeekQuery(week=week, category=cat, list="none", query="", value=0)]  # so it isn't refetched
            WeekQuery.objects.bulk_create(rows, ignore_conflicts=True)
            self.stdout.write(f"{n}/{len(weeks)} {week} {CATEGORIES[cat]}: {len(rows)} queries")
            time.sleep(60)  # 10 s drew 429s within ~20 requests (shared IP with interest)
