"""Daily Trends interest around each queued spike (SpikeDay) through TRENDS_PROXY, a rotating gateway (a new IP
per client). Windows under ~9 months come back daily."""
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from django.core.management.base import BaseCommand
from django.db import connection

from google_trends import api
from google_trends.models import SpikeDay

TRIES = 6  # about 1 in 5 proxy IPs gets through


def daily(s):
    for _ in range(TRIES):
        try:
            get = api.client(os.environ.get("TRENDS_PROXY"))
            w = api.widgets(get, s.query, f"{s.week - timedelta(days=30)} {s.week + timedelta(days=37)}")["TIMESERIES"]
            points = get("widgetdata/multiline", req=json.dumps(w["request"]), token=w["token"])["default"]["timelineData"]
            return {datetime.fromtimestamp(int(p["time"]), timezone.utc).date().isoformat(): p["value"][0] for p in points}
        except Exception:   # blocked or dead proxy IP: next IP
            time.sleep(2)
    return None


class Command(BaseCommand):
    help = "Fetch daily interest around every queued spike (SpikeDay)"

    def add_arguments(self, parser):
        parser.add_argument("--threads", type=int, default=8)

    def handle(self, threads, **_):
        todo = list(SpikeDay.objects.filter(daily__isnull=True))

        def one(s):
            d = daily(s)
            if d is not None:
                SpikeDay.objects.filter(pk=s.pk).update(daily=d)
            connection.close()
            return d is not None
        with ThreadPoolExecutor(threads) as ex:
            ok = sum(ex.map(one, todo))
        self.stdout.write(f"daily: {ok} of {len(todo)} fetched")
