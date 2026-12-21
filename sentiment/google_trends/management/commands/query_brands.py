"""Label which Google search queries are about a brand, with Claude Haiku via the Message Batches API.

shortcut: waits for each batch in-process like youtube's brands command; if killed mid-wait that batch is re-bought next run.
"""
import json
import time

from django.core.management.base import BaseCommand

from google_trends.models import QueryBrand, Search, WeekQuery
from youtube.management.commands.brands import API, MODEL, call

PER_REQUEST = 100  # queries are short: many per request
CHUNK = 500  # requests per batch
SYSTEM = ("You label Google search queries for brand analysis. Return only the queries that name or clearly refer to a "
          "commercial brand, company or branded product (not people, sports teams, shows or events unless they are a "
          "brand's product). Use the brand's canonical name (e.g. 'Nike', 'Apple') and the product if one is named.")
TOOL = {"name": "label", "description": "Branded queries", "input_schema": {
    "type": "object", "required": ["branded"], "properties": {
        "branded": {"type": "array", "items": {"type": "object", "required": ["query", "brand", "product"], "properties": {
            "query": {"type": "string", "description": "the query exactly as given"},
            "brand": {"type": "string"}, "product": {"type": "string", "description": "'' if none"}}}}}}}


class Command(BaseCommand):
    help = "Fill QueryBrand for every new search query with Claude Haiku"

    def handle(self, **_):
        while True:
            known = QueryBrand.objects.values("query")
            queries = sorted(set(WeekQuery.objects.exclude(list="none").exclude(query__in=known).values_list("query", flat=True))
                             | set(Search.objects.exclude(query__in=known).values_list("query", flat=True)))
            groups = [queries[i:i + PER_REQUEST] for i in range(0, len(queries), PER_REQUEST)][:CHUNK]
            if not groups:
                return
            batch = json.loads(call(API, {"requests": [{"custom_id": str(g), "params": {
                "model": MODEL, "max_tokens": 4096, "system": SYSTEM, "tools": [TOOL],
                "tool_choice": {"type": "tool", "name": "label"},
                "messages": [{"role": "user", "content": "\n".join(group)}]}}
                for g, group in enumerate(groups)]}))
            self.stdout.write(f"batch {batch['id']}: {sum(map(len, groups))} queries")
            while batch["processing_status"] != "ended":
                time.sleep(60)
                batch = json.loads(call(f"{API}/{batch['id']}"))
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
                    [QueryBrand(query=q, brand=str((branded.get(q.lower()) or {}).get("brand") or "")[:200],
                                product=str((branded.get(q.lower()) or {}).get("product") or "")[:200]) for q in group],   # Haiku sometimes sends null
                    ignore_conflicts=True)
                done += len(group)
            self.stdout.write(f"batch {batch['id']}: {done} labeled")
            if not done:
                return  # whole batch failed: don't loop forever
