"""Sharpe-3 round 23 data: 1-minute bars from EODHD (EODHD_API_KEY) for liquid ETFs, 2020-01 to the latest candle, regular hours only (09:30-16:00 New York).
One parquet per ticker under engine/.cache/backend/intraday/, so a stopped run resumes. EODHD serves at most ~120 days of 1m per request: fetched in 100-day chunks."""
import os, pathlib, datetime as dt, requests, pandas as pd

OUT = pathlib.Path("engine/.cache/backend/intraday"); OUT.mkdir(parents=True, exist_ok=True)
TICKERS = "SPY QQQ IWM DIA TLT IEF GLD SLV USO XLE XLF EEM".split()
K = os.environ["EODHD_API_KEY"]
start, end = dt.datetime(2020, 1, 1, tzinfo=dt.timezone.utc), dt.datetime(2026, 12, 12, tzinfo=dt.timezone.utc)

for tk in TICKERS:
    f = OUT / f"{tk}.parquet"
    if f.exists():
        continue
    parts, a = [], start
    while a < end:
        b = min(a + dt.timedelta(days=100), end)
        r = requests.get(f"https://eodhd.com/api/intraday/{tk}.US", params=dict(api_token=K, fmt="json", interval="1m", **{"from": int(a.timestamp()), "to": int(b.timestamp())}), timeout=120)
        r.raise_for_status()
        parts.append(pd.DataFrame(r.json()))
        a = b
    df = pd.concat(parts).drop_duplicates("timestamp")
    df["t"] = pd.to_datetime(df["timestamp"], unit="s", utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None)
    df = df.set_index("t").between_time("09:30", "15:59")[["open", "high", "low", "close", "volume"]].sort_index()
    df.to_parquet(f)
    print(tk, len(df), df.index[0], df.index[-1], df.index.normalize().nunique(), "days", flush=True)
