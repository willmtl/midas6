"""Why each queued spike happened: Trends' related queries for the spiking query from the week before to the week
after (through TRENDS_PROXY, a rotating gateway: a new IP per client), then a reason label per spike with Claude
Haiku via the Message Batches API. Rows are queued by engine/experiments/brand_successes.py."""
import json
import os
import time
import urllib.error
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db import connection

from google_trends import api
from google_trends.models import SpikeWhy
from youtube.management.commands.brands import API, MODEL, call

TRIES = 6  # about 1 in 5 proxy IPs gets through
REASONS = ["launch", "scandal", "recall_safety", "outage", "earnings_stock", "deal_promo", "merger", "bankruptcy_closing",
           "lawsuit_regulation", "ad_event", "viral_meme", "seasonal", "other"]
SYSTEM = ("A query spiked in US Google searches in the given week. From the brand and the searches that rose with it, "
          "pick the most likely reason people searched for it. launch = new product/film/menu item; ad_event = ad, "
          "sports or TV event, celebrity tie-in; seasonal = holiday/yearly sale or recurring event; other if unclear.")
TOOL = {"name": "reason", "description": "Reason for the spike", "input_schema": {
    "type": "object", "required": ["reason", "why"], "properties": {"reason": {"enum": REASONS},
    "why": {"type": "string", "description": "the event in one line, e.g. E. coli outbreak at Chipotle stores; empty if unknown"}}}}


def related(s):
    """Top and rising related queries of s.query from the week before to the week after the spike week."""
    for _ in range(TRIES):
        try:
            get = api.client(os.environ.get("TRENDS_PROXY"))
            w = api.widgets(get, s.query, f"{s.week - timedelta(days=7)} {s.week + timedelta(days=13)}").get("RELATED_QUERIES")
            if not w:
                return {"top": [], "rising": []}   # too few searches for related queries
            d = get("widgetdata/relatedsearches", req=json.dumps(w["request"]), token=w["token"])
        except (OSError, ValueError, KeyError):   # blocked or dead proxy IP (error, HTML or no widgets): next IP
            time.sleep(2)
            continue
        try:
            top, rising = d["default"]["rankedList"]
            return {k: [[x["query"], x["formattedValue"]] for x in v["rankedKeyword"]] for k, v in (("top", top), ("rising", rising))}
        except (KeyError, TypeError, ValueError):   # answer of an unexpected shape: a new IP won't change it, don't retry forever
            return {"top": [], "rising": [], "error": "unexpected shape"}
    return None


class Command(BaseCommand):
    help = "Fetch related queries and label the reason of every queued spike (SpikeWhy)"

    def add_arguments(self, parser):
        parser.add_argument("--threads", type=int, default=8)

    def handle(self, threads, **_):
        todo = list(SpikeWhy.objects.filter(related__isnull=True))

        def one(s):
            r = related(s)
            if r is not None:
                SpikeWhy.objects.filter(pk=s.pk).update(related=r)
            connection.close()
            return r is not None
        with ThreadPoolExecutor(threads) as ex:
            ok = sum(ex.map(one, todo))
        self.stdout.write(f"related: {ok} of {len(todo)} fetched")

        todo = list(SpikeWhy.objects.filter(related__isnull=False, why=""))
        if not todo:
            return
        batch = json.loads(call(API, {"requests": [{"custom_id": str(s.pk), "params": {
            "model": MODEL, "max_tokens": 200, "system": SYSTEM, "tools": [TOOL], "tool_choice": {"type": "tool", "name": "reason"},
            "messages": [{"role": "user", "content": f"Query: {s.query}\nBrand: {s.brand}\nWeek of {s.week}\n"
                          f"Rising with it: {', '.join(q for q, _ in s.related['rising'][:15]) or 'none'}\n"
                          f"Top with it: {', '.join(q for q, _ in s.related['top'][:10]) or 'none'}"}]}} for s in todo]}))
        self.stdout.write(f"batch {batch['id']}: {len(todo)} spikes")
        while batch["processing_status"] != "ended":
            time.sleep(60)
            try:
                batch = json.loads(call(f"{API}/{batch['id']}"))
            except urllib.error.URLError as e:   # network blip: the paid batch is still there, keep waiting
                self.stderr.write(f"poll {batch['id']}: {e}")
        done = 0
        for line in call(batch["results_url"]).splitlines():
            r = json.loads(line)
            if r["result"]["type"] != "succeeded":
                continue   # stays "", retried next run
            out = next((c["input"] for c in r["result"]["message"]["content"] if c["type"] == "tool_use"), {})
            if out.get("reason") in REASONS:
                done += SpikeWhy.objects.filter(pk=int(r["custom_id"])).update(
                    reason=out["reason"], why=str(out.get("why") or "")[:300] or "-")   # "-" = no event known: not re-asked
        self.stdout.write(f"batch {batch['id']}: {done} labeled")
