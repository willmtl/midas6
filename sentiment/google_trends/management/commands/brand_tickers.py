"""Map labeled brands to the US ticker of their parent company with Claude Haiku (one sync request per 200 brands)."""
import json

from django.core.management.base import BaseCommand

from google_trends.models import BrandTicker, QueryBrand
from youtube.management.commands.brands import MODEL, call
from youtube.models import Video

GROUP = 200
SYSTEM = ("For each brand give the US stock ticker of the publicly traded company that owns it (the parent, e.g. "
          "'Instagram' -> META, 'George Foreman' -> SPB). Foreign parents: their US ADR, OTC included (e.g. "
          "'BMW' -> BMWYY, 'Sephora' -> LVMUY). '' if private, government, or not a company. "
          "Use the ticker the company trades under today, or its last ticker if delisted (e.g. Twitter -> TWTR).")
TOOL = {"name": "tickers", "description": "Ticker per brand", "input_schema": {
    "type": "object", "required": ["brands"], "properties": {
        "brands": {"type": "array", "items": {"type": "object", "required": ["brand", "ticker", "company"], "properties": {
            "brand": {"type": "string", "description": "the brand exactly as given"},
            "ticker": {"type": "string"}, "company": {"type": "string"}}}}}}}


class Command(BaseCommand):
    help = "Fill BrandTicker for every new brand from searches and videos"

    def handle(self, **_):
        known = set(BrandTicker.objects.values_list("brand", flat=True))
        brands = sorted((set(QueryBrand.objects.exclude(brand="").values_list("brand", flat=True))
                         | set(Video.objects.exclude(main_brand="").values_list("main_brand", flat=True))) - known)
        for i in range(0, len(brands), GROUP):
            group = brands[i:i + GROUP]
            msg = json.loads(call("https://api.anthropic.com/v1/messages", {
                "model": MODEL, "max_tokens": 16000, "system": SYSTEM, "tools": [TOOL],
                "tool_choice": {"type": "tool", "name": "tickers"}, "messages": [{"role": "user", "content": "\n".join(group)}]}))
            out = next(c["input"] for c in msg["content"] if c["type"] == "tool_use")
            got = {b["brand"]: b for b in out["brands"] if isinstance(b, dict) and b.get("brand") in group}
            BrandTicker.objects.bulk_create(  # brands missing from the answer stay unmapped, retried next run
                [BrandTicker(brand=b, ticker=got[b]["ticker"].upper().strip()[:10], company=got[b]["company"][:200]) for b in got],
                ignore_conflicts=True)
            self.stdout.write(f"{i + len(group)}/{len(brands)} brands, {sum(1 for b in got.values() if b['ticker'])} listed")
