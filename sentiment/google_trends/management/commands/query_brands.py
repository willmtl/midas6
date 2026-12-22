"""Label which Google search queries are about a brand, with Claude Haiku via the Message Batches API.

shortcut: waits for each batch in-process like youtube's brands command; if killed mid-wait that batch is re-bought next run.
"""
import json
import time
import urllib.error

from django.core.management.base import BaseCommand

from google_trends.models import QueryBrand, Search, WeekQuery
from youtube.management.commands.brands import API, MODEL, call

PER_REQUEST = 100  # queries are short: many per request
CHUNK = 500  # requests per batch
SYSTEM = ("You label Google search queries for brand analysis. Return only the queries that name or clearly refer to a "
          "commercial brand, company or branded product, including films, TV shows, games and apps (brand = the studio "
          "or franchise owner, e.g. 'minions movie' -> Illumination, product Minions); not people, sports teams or events "
          "unless they are a brand's product. Use the brand's canonical name (e.g. 'Nike', 'Apple') and the product if one is named.")
TOOL = {"name": "label", "description": "Branded queries", "input_schema": {
    "type": "object", "required": ["branded"], "properties": {
        "branded": {"type": "array", "items": {"type": "object", "required": ["query", "brand", "product"], "properties": {
            "query": {"type": "string", "description": "the query exactly as given"},
            "brand": {"type": "string"}, "product": {"type": "string", "description": "'' if none"}}}}}}}


class Command(BaseCommand):
    help = "Fill QueryBrand for every new search query with Claude Haiku"

    def add_arguments(self, parser):
        parser.add_argument("--relabel", action="store_true", help="ask again for queries saved without a brand (after a prompt change)")

    def handle(self, relabel=False, **_):
        asked = set()  # --relabel: queries already re-asked this run
        while True:
            known = QueryBrand.objects.values("query")
            queries = sorted(set(QueryBrand.objects.filter(brand="").values_list("query", flat=True)) - asked) if relabel else sorted(set(WeekQuery.objects.exclude(list="none").exclude(query__in=known).values_list("query", flat=True))
                             | set(Search.objects.exclude(query__in=known).values_list("query", flat=True)))
            groups = [queries[i:i + PER_REQUEST] for i in range(0, len(queries), PER_REQUEST)][:CHUNK]
            if not groups:
                return
            asked.update(queries[:PER_REQUEST * CHUNK])
            batch = json.loads(call(API, {"requests": [{"custom_id": str(g), "params": {
                "model": MODEL, "max_tokens": 4096, "system": SYSTEM, "tools": [TOOL],
                "tool_choice": {"type": "tool", "name": "label"},
                "messages": [{"role": "user", "content": "\n".join(group)}]}}
                for g, group in enumerate(groups)]}))
            self.stdout.write(f"batch {batch['id']}: {sum(map(len, groups))} queries")
            while batch["processing_status"] != "ended":
                time.sleep(60)
                try:
                    batch = json.loads(call(f"{API}/{batch['id']}"))
                except urllib.error.URLError as e:   # network blip: the paid batch is still there, keep waiting
                    self.stderr.write(f"poll {batch['id']}: {e}")
            done = 0
            for line in call(batch["results_url"]).splitlines():
                r = json.loads(line)
                if r["result"]["type"] != "succeeded" or r["result"]["message"].get("stop_reason") == "max_tokens":
                    continue  # errored/expired/cut off (the missing queries would be saved as "no brand"): retried next run
                group = groups[int(r["custom_id"])]
                out = next(c["input"] for c in r["result"]["message"]["content"] if c["type"] == "tool_use")
                # matched by text: numbered lists got labels shifted onto neighbouring queries
                try:
                    branded = {b["query"].strip().lower(): b for b in out["branded"]
                               if not b["brand"].startswith("<")}  # Haiku sometimes answers "<UNKNOWN>" for non-brands
                except (TypeError, KeyError, AttributeError):
                    continue  # malformed tool output: stays unlabeled, retried next run
                QueryBrand.objects.bulk_create(
                    [QueryBrand(query=q, brand=str((branded.get(q.strip().lower()) or {}).get("brand") or "")[:200],
                                product=str((branded.get(q.strip().lower()) or {}).get("product") or "")[:200]) for q in group],   # Haiku sometimes sends null
                    update_conflicts=True, unique_fields=["query"], update_fields=["brand", "product"])   # --relabel overwrites
                done += len(group)
            self.stdout.write(f"batch {batch['id']}: {done} labeled")
            if not done:
                return  # whole batch failed: don't loop forever
