"""SPX box spread implied borrow rate from ThetaData quotes at one time of day. For each expiry: quotes of all strikes, then
every strike pair (K1 < K2, width >= 500) within 15% of spot: box mid = (C1 - C2) + (P2 - P1) mids, rate = (width / mid)^(365/days) - 1.
Borrowing = selling the box; the sell-at-bid price (worst case) is shown too. Cache: engine/.cache/spx_box/<root>_<exp>_<day>.parquet.
Usage: python engine/experiments/box/box_rate.py 2026-12-24 12:50 2027-03-19 2027-06-17 2027-12-17"""
import os, sys, time, datetime as dt
from pathlib import Path
import numpy as np, polars as pl
day, at = dt.date.fromisoformat(sys.argv[1]), sys.argv[2] + ":00"
C = Path("engine/.cache/spx_box"); C.mkdir(parents=True, exist_ok=True)
TC = None


def quotes(root, exp):
    global TC
    p = C / f"{root}_{exp}_{day}_{at[:5].replace(':', '')}.parquet"
    if p.exists(): return pl.read_parquet(p)
    from engine.theta_rest import ThetaClient
    for k in range(6):
        try:
            TC = TC or ThetaClient(api_key=os.environ["THETADATA_API_KEY"])
            df = TC.option_history_quote(symbol=root, expiration=exp, interval="1m", date=day, strike="*", right="both",
                                         start_time=at, end_time=at).select("strike", "right", "bid", "ask")
            df.write_parquet(p); return df
        except Exception as x:
            print(root, exp, "retry", str(x)[:100]); time.sleep(2 ** k)
            if "UNAUTH" in str(x): TC = None
    return None


for e in sys.argv[3:]:
    exp = dt.date.fromisoformat(e); days = (exp - day).days
    for root in ("SPX", "SPXW"):
        q = quotes(root, exp)
        if q is not None and len(q): break
    if q is None or not len(q): print(e, "no quotes"); continue
    q = q.filter((pl.col("bid") > 0) & (pl.col("ask") > 0)).with_columns(mid=(pl.col("bid") + pl.col("ask")) / 2)
    c = {r["strike"]: r for r in q.filter(pl.col("right").str.to_uppercase().str.starts_with("C")).iter_rows(named=True)}
    p = {r["strike"]: r for r in q.filter(pl.col("right").str.to_uppercase().str.starts_with("P")).iter_rows(named=True)}
    ks = sorted(set(c) & set(p))
    S = np.median([c[k]["mid"] - p[k]["mid"] + k for k in ks])           # parity forward, close enough to spot for the 15% band
    ks = [k for k in ks if abs(k / S - 1) < .15 and k % 100 == 0]
    mids, bids = [], []
    for i, k1 in enumerate(ks):
        for k2 in ks[i + 1:]:
            w = k2 - k1
            if w < 500: continue
            m = c[k1]["mid"] - c[k2]["mid"] + p[k2]["mid"] - p[k1]["mid"]
            b = c[k1]["bid"] - c[k2]["ask"] + p[k2]["bid"] - p[k1]["ask"]
            if 0 < m < w: mids.append((w / m) ** (365 / days) - 1)
            if 0 < b < w: bids.append((w / b) ** (365 / days) - 1)
    print(f"{root} {e} ({days}d, forward {S:.0f}, {len(mids)} pairs): mid rate median {np.median(mids):.2%} "
          f"[25-75% {np.percentile(mids, 25):.2%} - {np.percentile(mids, 75):.2%}], sell-at-bid median {np.median(bids):.2%}")
