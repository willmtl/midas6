import http.client
import json
import os
import queue
import re
import threading
import time
import urllib.error
import urllib.request
from datetime import date, timedelta

from django.core.management.base import BaseCommand
from django.db import DatabaseError, connection

from google_trends import api
from google_trends.models import WeekQuery

PAUSE = 30  # s between requests; 10 s drew 429s within ~20 requests
# free public HTTP proxies; most are dead, the rest get dropped at their first error
PROXY_LIST = ("https://api.proxyscrape.com/v4/free-proxy-list/get?request=display_proxies&protocol=http"
              "&proxy_format=ipport&format=text&timeout=5000")

# 0 = all searches; the rest let brands that never reach the national top 25 show up in their niche
CATEGORIES = {0: "All", 44: "Beauty & Fitness", 71: "Food & Drink", 276: "Restaurants", 18: "Shopping", 68: "Apparel",
              432: "Toys", 8: "Games", 47: "Autos & Vehicles", 5: "Computers & Electronics", 78: "Consumer Electronics",
              382: "Mobile & Wireless", 11: "Home & Garden", 45: "Health", 7: "Finance", 13: "Internet & Telecom",
              67: "Travel", 20: "Sports", 3: "Arts & Entertainment", 66: "Pets & Animals", 12: "Business & Industrial"}


def fetch(get, cat, week):
    """Stores the top and rising queries of one week and category."""
    req = {"comparisonItem": [{"keyword": "", "geo": "US", "time": f"{week} {week + timedelta(days=6)}"}],
           "category": cat, "property": ""}
    # one week per request: with several comparison items Google returns no RELATED_QUERIES widget
    w = next((w for w in get("explore", req=json.dumps(req))["widgets"] if w["id"].startswith("RELATED_QUERIES")), None)
    lists = [] if w is None else get("widgetdata/relatedsearches", req=json.dumps(w["request"]), token=w["token"])["default"]["rankedList"]
    rows = [WeekQuery(week=week, category=cat, list=name, query=k["query"], value=k["value"])
            for name, l in zip(["top", "rising"], lists) for k in l["rankedKeyword"]]
    rows = rows or [WeekQuery(week=week, category=cat, list="none", query="", value=0)]  # so it isn't refetched
    WeekQuery.objects.bulk_create(rows, ignore_conflicts=True)


class Command(BaseCommand):
    help = "Top and rising US searches per week and category, all searches back to 2004 first; skips ones already stored."

    def add_arguments(self, parser):
        parser.add_argument("--proxies", type=int, default=0, help="threads, each through its own free proxy (0: direct)")

    def handle(self, **opts):
        done = set(WeekQuery.objects.values_list("week", "category").distinct())
        monday = date.today() - timedelta(days=date.today().weekday() + 7)  # last complete week
        todo = [(cat, monday - timedelta(weeks=k)) for k in range((monday - date(2004, 1, 5)).days // 7 + 1)
                for cat in CATEGORIES if (monday - timedelta(weeks=k), cat) not in done]
        todo.sort(key=lambda t: t[0] != 0)  # all searches first, then the categories
        if not opts["proxies"]:
            get = api.client()
            for n, (cat, week) in enumerate(todo, 1):
                try:
                    fetch(get, cat, week)
                except urllib.error.HTTPError as e:
                    if e.code == 429:
                        self.stdout.write(f"stopped at {week} {CATEGORIES[cat]}: {e}")  # rate limited, next run continues
                        return
                    self.stdout.write(f"skipped {week} {CATEGORIES[cat]}: {e!r}")  # other HTTP error: this week only
                except (OSError, ValueError, KeyError, StopIteration, http.client.HTTPException) as e:  # bad answer for this week: skip it, retried next run
                    self.stdout.write(f"skipped {week} {CATEGORIES[cat]}: {e!r}")
                self.stdout.write(f"{n}/{len(todo)} {week} {CATEGORIES[cat]}")
                time.sleep(PAUSE)
            return

        proxies = queue.Queue()
        if os.environ.get("TRENDS_PROXY"):  # paid rotating gateway (user:pass@host:port): a new IP per connection
            for _ in range(len(todo) * 3):
                proxies.put(os.environ["TRENDS_PROXY"])
        else:
            with urllib.request.urlopen(PROXY_LIST, timeout=60) as r:  # untrusted list: keep only ip:port lines
                for p in re.findall(r"^\d{1,3}(?:\.\d{1,3}){3}:\d{1,5}$", r.read().decode(errors="ignore"), re.M):
                    proxies.put(p)
        work = queue.Queue()
        for t in todo:
            work.put(t)
        n = [0]

        def worker():
            while True:
                try:
                    proxy = proxies.get_nowait()
                    get = api.client(proxy)
                except queue.Empty:
                    break  # no proxies left
                except Exception:
                    continue
                while True:
                    try:
                        cat, week = work.get_nowait()
                    except queue.Empty:
                        connection.close()
                        return
                    try:
                        fetch(get, cat, week)
                    except (OSError, ValueError, KeyError, StopIteration, http.client.HTTPException, DatabaseError):  # dead or blocked proxy: give the week back, drop the proxy
                        work.put((cat, week))
                        break
                    n[0] += 1
                    self.stdout.write(f"{n[0]}/{len(todo)} {week} {CATEGORIES[cat]}")  # no proxy: it may hold credentials
                    time.sleep(PAUSE)
            connection.close()

        threads = [threading.Thread(target=worker) for _ in range(opts["proxies"])]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.stdout.write(f"{n[0]} weeks stored, {work.qsize()} left (out of proxies)")
