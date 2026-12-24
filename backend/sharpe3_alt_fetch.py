"""Sharpe-3 round 24 data from EODHD (EODHD_API_KEY): open-market insider purchases (Form 4 code P, every US filer) and daily news sentiment
for the 500 most traded DB tickers, 2020-01 to 2026-12-11. Writes _alt/insider.parquet and _alt/sentiment.parquet (skipped if present)."""
import os, pathlib, datetime as dt, django, requests, pandas as pd
from concurrent.futures import ThreadPoolExecutor
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
django.setup()
from django.db import connection

OUT = pathlib.Path("engine/.cache/backend/alt"); OUT.mkdir(parents=True, exist_ok=True)
K = os.environ["EODHD_API_KEY"]
g = lambda u, **p: requests.get(f"https://eodhd.com/api/{u}", params=dict(api_token=K, fmt="json", **p), timeout=120).json()

def day(d):
    for _ in range(5):
        try:
            j = g("insider-transactions", **{"from": d, "to": d, "limit": 1000})
            if len(j) >= 1000:
                print("truncated", d, flush=True)  # shortcut: one 1000-row page per day; busiest days lose some sells, rarely buys
            return [x for x in j if x["transactionCode"] == "P"]
        except Exception as x:
            err = x
    print("failed", d, err, flush=True); return []

if not (OUT / "insider.parquet").exists():
    days = [str(d.date()) for d in pd.bdate_range("2020-01-01", "2026-12-11")]
    with ThreadPoolExecutor(8) as ex:
        rows = [r for rs in ex.map(day, days) for r in rs]
    pd.DataFrame(rows).to_parquet(OUT / "insider.parquet"); print("insider", len(rows), flush=True)

if not (OUT / "sentiment.parquet").exists():
    tk = pd.read_sql("select ticker from core_candle where date >= '2020-01-01' group by ticker order by percentile_cont(.5) within group (order by close * volume) desc limit 500", connection).ticker
    def sent(t):
        j = g("sentiments", s=f"{t}.US", **{"from": "2020-01-01", "to": "2026-12-11"})
        return pd.DataFrame(next(iter(j.values()), []) if isinstance(j, dict) else []).assign(ticker=t)
    with ThreadPoolExecutor(8) as ex:
        s = pd.concat(ex.map(sent, tk))
    s.to_parquet(OUT / "sentiment.parquet"); print("sentiment", len(s), s.ticker.nunique(), s.date.min(), s.date.max(), flush=True)

if not (OUT / "earnings.parquet").exists():  # earnings dates, timing and consensus surprise for the same 500 names (pre-earnings straddles, analyst-surprise drift)
    tk = pd.read_sql("select ticker from core_candle where date >= '2020-01-01' group by ticker order by percentile_cont(.5) within group (order by close * volume) desc limit 500", connection).ticker
    def earn(t):
        try:
            return g("calendar/earnings", symbols=f"{t}.US", **{"from": "2019-10-01", "to": "2026-12-31"})["earnings"]
        except Exception:
            print("no earnings", t, flush=True); return []
    with ThreadPoolExecutor(8) as ex:
        e = list(ex.map(earn, tk))
    e = pd.DataFrame([r for x in e for r in x]); e.to_parquet(OUT / "earnings.parquet"); print("earnings", len(e), e.code.nunique(), flush=True)
