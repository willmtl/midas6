"""Sharpe-3 round 27 data: SPY 0DTE option quotes at 10:00 (ThetaData option_history_quote, 1m bar 10:00), 15 strikes either side of the money,
for every SPY daily expiration since 2022-11-14 (Mon-Fri expirations). One parquet per day under _0dte/ (empty = no data), so a stopped run resumes."""
import os, sys, time, pathlib, datetime as dt, pandas as pd
from engine.theta_rest import ThetaClient  # through the shared Theta Terminal: a direct login kicks its session

OUT = pathlib.Path("engine/.cache/backend/0dte"); OUT.mkdir(parents=True, exist_ok=True)
c = ThetaClient(api_key=os.environ["THETADATA_API_KEY"])
for d in pd.bdate_range("2022-11-14", "2026-12-18")[::-1]:  # newest first
    f = OUT / f"{d:%Y%m%d}.parquet"
    if f.exists():
        continue
    t = time.time()
    for attempt in range(5):
        try:
            df = c.option_history_quote(symbol="SPY", expiration=d.date(), date=d.date(), interval="1m", start_time="10:00:00", end_time="10:00:00", strike_range=15).to_pandas()
            df.to_parquet(f); break
        except Exception as x:
            if any(k in str(x) for k in ("NOT_FOUND", "No data")):
                f.touch(); break  # holiday
            if attempt == 4:
                print(d.date(), str(x)[:120], flush=True)
            time.sleep(10); c = ThetaClient(api_key=os.environ["THETADATA_API_KEY"])
    if "probe" in sys.argv:
        print(d.date(), f"{time.time() - t:.1f}s", len(pd.read_parquet(f)) if f.stat().st_size else 0, flush=True)
        print(pd.read_parquet(f).head(3).to_string()[:600]); break
