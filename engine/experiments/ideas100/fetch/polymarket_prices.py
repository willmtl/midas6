"""Price history of each market's first outcome token for engine/.cache/polymarket_hist/markets.parquet ->
prices/<YYYY-MM>.parquet (month of closed_time, else end_date), columns token, t (unix s), p, res_s.
The old clob /prices-history is retired; data-api v2 serves 12-hour buckets for full history (docs claim 3 h, but bucket_seconds=10800 returns 12 h spacing;
hourly exists only ~30-90 days back), so interval=max at the default 12 h. AMM-era (2020-22) markets have no CLOB history (empty).
  Default cut: volume >= $250k plus every Fed/FOMC/rate market >= $10k.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ideas100/fetch/polymarket_prices.py [min_volume]"""
import json, os, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from common import get

OUT = "engine/.cache/polymarket_hist"
os.makedirs(f"{OUT}/prices", exist_ok=True)
VMIN = float(sys.argv[1]) if len(sys.argv) > 1 else 250000  # 552k markets >= $10k is ~1.5 days of requests: cut
U = "https://data-api.polymarket.com/v2/prices-history?interval=max&limit=10000&token_id="
m = pd.read_parquet(f"{OUT}/markets.parquet")
FED = r"\bFed\b|FOMC|interest rate|rate cut|rate hike|Powell|fed funds"
m = m[(m.volume >= VMIN) | (m.question.str.contains(FED, case=False, regex=True) & (m.volume >= 10000))].copy()
m["tok"] = m.clob_token_ids.map(lambda s: (json.loads(s) or [None])[0] if s and s != "null" else None)
m = m[m.tok.notna()]
m["mon"] = m.closed_time.fillna(m.end_date).dt.strftime("%Y-%m")
print(len(m), "markets with token, vol >=", VMIN, "or Fed-related", flush=True)
for mon, g in sorted(m.groupby("mon")):
    f = f"{OUT}/prices/{mon}.parquet"
    if os.path.exists(f):
        continue
    rows = []
    for t in g.tok.unique():
        cur = ""
        while True:
            d = get(U + t + (f"&cursor={cur}" if cur else ""), min_gap=0.22)
            rows += [(t, x["timestamp"], x["price"], x.get("resolution_seconds")) for x in d.get("data") or []]
            cur = (d.get("pagination") or {}).get("next_cursor")
            if not cur or not (d.get("pagination") or {}).get("has_more"):
                break
    pd.DataFrame(rows, columns=["token", "t", "p", "res_s"]).to_parquet(f, index=False)
    print(mon, len(g), "markets", len(rows), "points", flush=True)
