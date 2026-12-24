"""Map labeled brands to the US-traded parent company over time, since 2004 (one sync request per 20 brands).

Opus, not Haiku: Haiku got many parents and acquisition dates wrong (Yahoo -> AABVF, Chivas -> PDD, Planters -> KHC).
"""
import json
from datetime import date

from django.core.management.base import BaseCommand

from google_trends.models import BrandTicker, QueryBrand
from youtube.management.commands.brands import call
from youtube.models import Video

GROUP = 20
MODEL = "claude-opus-5-5"
SYSTEM = ("For each brand give who owned it from 2004-01-01 to today: one period per owner, oldest first, each with the "
          "date that owner took over (deal close; '2004-01-01' for the first) and the US stock ticker of the closest "
          "publicly traded company above the brand then (its own stock if listed, even when majority owned: T-Mobile -> TMUS) (e.g. Instagram: '2004-01-01' '' private, '2012-09-06' FB, '2022-06-09' META; "
          "Yahoo: '2004-01-01' YHOO, '2017-06-13' VZ, '2021-09-01' APO). Foreign parents: their US ADR, OTC included "
          "(BMW -> BMWYY, Sephora -> LVMUY). If the owner is private, walk up its owners until a publicly traded one: a "
          "private company held by a listed parent, investment firm or fund counts (Needoh -> Schylling -> Gladstone "
          "Investment GAIN; Yahoo -> Apollo APO). Ticker '' only if no listed company sits above it (founder, family or "
          "unlisted fund owned), or government, or not a company. Use the ticker as it "
          "traded in that period (a rename is a new period). Be exact; leave out a brand you don't know. Answer only by calling the tickers tool.")
TOOL = {"name": "tickers", "description": "Ticker per brand", "input_schema": {
    "type": "object", "required": ["brands"], "properties": {
        "brands": {"type": "array", "items": {"type": "object", "required": ["brand", "owners"], "properties": {
            "brand": {"type": "string", "description": "the brand exactly as given"},
            "owners": {"type": "array", "items": {"type": "object", "required": ["from", "ticker", "company"], "properties": {
                "from": {"type": "string", "description": "YYYY-MM-DD"}, "ticker": {"type": "string"},
                "company": {"type": "string"}}}}}}}}}}


class Command(BaseCommand):
    help = "Fill BrandTicker for every new brand from searches and videos"

    def handle(self, **_):
        known = set(BrandTicker.objects.values_list("brand", flat=True))   # owners [] = model did not know: not re-asked
        brands = sorted((set(QueryBrand.objects.exclude(brand="").values_list("brand", flat=True))
                         | set(Video.objects.exclude(main_brand="").values_list("main_brand", flat=True))) - known)
        for i in range(0, len(brands), GROUP):
            group = brands[i:i + GROUP]
            msg = json.loads(call("https://api.anthropic.com/v1/messages", {
                "model": MODEL, "max_tokens": 16000, "system": SYSTEM, "tools": [TOOL],
                "messages": [{"role": "user", "content": "\n".join(group)}]}))
            out = next((c["input"] for c in msg["content"] if c["type"] == "tool_use"), {"brands": []})  # Opus: no forced tool_choice
            got = {b["brand"]: b for b in out["brands"] if isinstance(b, dict) and b.get("brand") in group}
            rows = []
            if msg.get("stop_reason") == "tool_use":   # complete answer: a brand left out is one the model doesn't know
                rows += [BrandTicker(brand=b) for b in group if b not in got]
            for b in got:
                try:
                    owners = sorted(({"from": date.fromisoformat(o["from"]).isoformat(), "ticker": o["ticker"].upper().strip()[:10],
                                      "company": o["company"][:200]} for o in got[b]["owners"]), key=lambda o: o["from"])
                except (TypeError, KeyError, ValueError, AttributeError):
                    continue
                if owners:
                    rows.append(BrandTicker(brand=b, ticker=owners[-1]["ticker"], company=owners[-1]["company"], owners=owners))
            BrandTicker.objects.bulk_create(rows, update_conflicts=True, unique_fields=["brand"],
                                            update_fields=["ticker", "company", "owners"])
            self.stdout.write(f"{i + len(group)}/{len(brands)} brands, {len(rows)} saved")
