"""Deribit BTC option trades 08:00-09:00 UTC each day, 2020-01-01..today, from history.deribit.com
-> engine/.cache/deribit/options_trades/btc_opt_trades_0800_<year>.parquet (resumable per day in _days/).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ideas100/fetch/deribit_option_trades.py"""
import os, sys, datetime as dt
import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from common import get

OUT = "engine/.cache/deribit/options_trades"
DAYS = f"{OUT}/_days"
os.makedirs(DAYS, exist_ok=True)
U = "https://history.deribit.com/api/v2/public/get_last_trades_by_currency_and_time?currency=BTC&kind=option&count=1000&sorting=asc"
COLS = ["trade_id", "instrument_name", "timestamp", "price", "mark_price", "iv", "index_price", "amount", "direction"]

d, today = dt.date(2020, 1, 1), dt.date.today()
while d <= today:
    f = f"{DAYS}/{d}.parquet"
    if not os.path.exists(f) or d >= today - dt.timedelta(days=1):
        s = int(dt.datetime(d.year, d.month, d.day, 8, tzinfo=dt.timezone.utc).timestamp() * 1000)
        e, rows, start = s + 3600_000, {}, s
        while True:
            r = get(f"{U}&start_timestamp={start}&end_timestamp={e}", min_gap=0.25)["result"]
            for t in r["trades"]:
                rows[t["trade_id"]] = {k: t.get(k) for k in COLS}
            if not r.get("has_more") or not r["trades"]:
                break
            nxt = max(t["timestamp"] for t in r["trades"])
            start = nxt if nxt > start else start + 1
        pd.DataFrame(list(rows.values()), columns=COLS).to_parquet(f, index=False)
        if d.day == 1:
            print(d, len(rows), flush=True)
    d += dt.timedelta(days=1)

parts = [pd.read_parquet(f"{DAYS}/{x}") for x in sorted(os.listdir(DAYS))]
df = pd.concat([p for p in parts if len(p)], ignore_index=True).drop_duplicates("trade_id")
df["time"] = pd.to_datetime(df.timestamp, unit="ms", utc=True)
for y, g in df.groupby(df.time.dt.year):
    g.sort_values("timestamp").to_parquet(f"{OUT}/btc_opt_trades_0800_{y}.parquet", index=False)
    print(y, len(g), g.time.min(), g.time.max(), g.time.dt.date.nunique(), "days")
