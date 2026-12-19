import json
import time
import urllib.error
from datetime import date, timedelta

from django.core.management.base import BaseCommand

from google_trends import api
from google_trends.models import WeekQuery

PAUSE = 30  # s between requests; 10 s drew 429s within ~20 requests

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
        blocks = []  # 5 consecutive weeks of one category share one explore request (one comparison item each)
        while monday >= date(2004, 1, 5):
            block = [monday - timedelta(weeks=i) for i in range(5) if monday - timedelta(weeks=i) >= date(2004, 1, 5)]
            blocks += [(cat, [w for w in block if (w, cat) not in done]) for cat in CATEGORIES]
            monday -= timedelta(weeks=5)
        blocks = [(cat, ws) for cat, ws in blocks if ws]
        for n, (cat, ws) in enumerate(blocks, 1):
            try:
                req = {"comparisonItem": [{"keyword": "", "geo": "US", "time": f"{w} {w + timedelta(days=6)}"} for w in ws],
                       "category": cat, "property": ""}
                related = [w for w in get("explore", req=json.dumps(req))["widgets"] if w["id"].startswith("RELATED_QUERIES")]
                time.sleep(PAUSE)
                for w in related:
                    week = next((d for d in ws if str(d) in json.dumps(w["request"])), None)
                    if week is None:
                        continue  # can't tell which week: refetched next run
                    lists = get("widgetdata/relatedsearches", req=json.dumps(w["request"]), token=w["token"])["default"]["rankedList"]
                    rows = [WeekQuery(week=week, category=cat, list=name, query=k["query"], value=k["value"])
                            for name, l in zip(["top", "rising"], lists) for k in l["rankedKeyword"]]
                    rows = rows or [WeekQuery(week=week, category=cat, list="none", query="", value=0)]  # so it isn't refetched
                    WeekQuery.objects.bulk_create(rows, ignore_conflicts=True)
                    time.sleep(PAUSE)
            except urllib.error.HTTPError as e:
                self.stdout.write(f"stopped at {ws[0]} {CATEGORIES[cat]}: {e}")  # 429: rate limited, next run continues
                return
            self.stdout.write(f"{n}/{len(blocks)} {ws[0]} {CATEGORIES[cat]}: {len(related)} weeks")
