import json
import time
import urllib.error
from datetime import date, timedelta

from django.core.management.base import BaseCommand

from google_trends import api
from google_trends.models import WeekQuery


class Command(BaseCommand):
    help = "Top and rising US searches per week, newest first, back to 2004; skips weeks already stored."

    def handle(self, **opts):
        get = api.client()
        done = set(WeekQuery.objects.values_list("week", flat=True).distinct())
        monday = date.today() - timedelta(days=date.today().weekday() + 7)  # last complete week
        weeks = []
        while monday >= date(2004, 1, 5):
            if monday not in done:
                weeks.append(monday)
            monday -= timedelta(weeks=1)
        for n, week in enumerate(weeks, 1):
            try:
                w = api.widgets(get, "", f"{week} {week + timedelta(days=6)}")["RELATED_QUERIES"]
                lists = get("widgetdata/relatedsearches", req=json.dumps(w["request"]), token=w["token"])["default"]["rankedList"]
            except urllib.error.HTTPError as e:
                self.stdout.write(f"stopped at {week}: {e}")  # 429: rate limited, next run continues
                return
            rows = [WeekQuery(week=week, list=name, query=k["query"], value=k["value"])
                    for name, l in zip(["top", "rising"], lists) for k in l["rankedKeyword"]]
            WeekQuery.objects.bulk_create(rows, ignore_conflicts=True)
            self.stdout.write(f"{n}/{len(weeks)} {week}: {len(rows)} queries")
            time.sleep(10)
