"""Binance 'New Cryptocurrency Listing' announcements (catalogId 48), all pages -> engine/.cache/binance_listings/listings.parquet.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ideas100/fetch/binance_listings.py"""
import os, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from common import get

OUT = "engine/.cache/binance_listings"
os.makedirs(OUT, exist_ok=True)
U = "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?type=1&catalogId=48&pageSize=50&pageNo="
rows, n, total = [], 1, None
while True:
    c = get(U + str(n), min_gap=0.5)["data"]["catalogs"][0]
    total = c.get("total")
    a = c.get("articles") or []
    rows += [{k: x.get(k) for k in ("id", "code", "title", "releaseDate")} for x in a]
    if not a or len(rows) >= (total or 0):
        break
    n += 1
df = pd.DataFrame(rows).drop_duplicates("code")
df["release_time"] = pd.to_datetime(df.releaseDate, unit="ms", utc=True)
df.sort_values("release_time").to_parquet(f"{OUT}/listings.parquet", index=False)
print("total", total, "got", len(df), "pages", n, df.release_time.min(), df.release_time.max())
