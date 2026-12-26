"""Polymarket closed markets with volume >= $10k (gamma keyset pagination) -> engine/.cache/polymarket_hist/markets.parquet.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ideas100/fetch/polymarket_markets.py"""
import json, os, sys, urllib.parse
import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from common import get

OUT = "engine/.cache/polymarket_hist"
os.makedirs(OUT, exist_ok=True)
G = "https://gamma-api.polymarket.com/markets/keyset?closed=true&limit=100&volume_num_min=10000"


def j(x):
    if isinstance(x, str):
        try:
            return json.loads(x)
        except ValueError:
            return x
    return x


rows, cur, n = [], None, 0
while True:
    d = get(G + (f"&after_cursor={urllib.parse.quote(cur)}" if cur else ""), min_gap=0.25)
    for m in d.get("markets", []):
        ev = (m.get("events") or [{}])[0]
        rows.append(dict(
            id=m.get("id"), question=m.get("question"), slug=m.get("slug"), condition_id=m.get("conditionId"),
            category=m.get("category") or ev.get("category"), event_id=ev.get("id"), event_slug=ev.get("slug"),
            event_title=ev.get("title"), tags=json.dumps([t.get("label") for t in (m.get("tags") or ev.get("tags") or [])]),
            start_date=m.get("startDate"), end_date=m.get("endDate"), closed_time=m.get("closedTime"),
            outcomes=json.dumps(j(m.get("outcomes"))), outcome_prices=json.dumps(j(m.get("outcomePrices"))),
            clob_token_ids=json.dumps(j(m.get("clobTokenIds"))), volume=float(m.get("volume") or 0),
            neg_risk=m.get("negRisk"), uma_resolution_status=m.get("umaResolutionStatus")))
    n += 1
    if n % 50 == 0:
        print(n, len(rows), rows[-1]["end_date"], flush=True)
    cur = d.get("next_cursor")
    if not cur or not d.get("markets"):
        break
df = pd.DataFrame(rows).drop_duplicates("id")
for c in ("start_date", "end_date", "closed_time"):
    df[c] = pd.to_datetime(df[c], utc=True, errors="coerce", format="mixed")
df.to_parquet(f"{OUT}/markets.parquet", index=False)
print("markets", len(df), df.end_date.min(), df.end_date.max(), (df.volume >= 50000).sum(), "with vol>=50k")
