"""Feasibility of hedging flagship picks with their own puts: for a random sample of 2023+ picks, does the stock have a listed
chain on the entry day, and what is the relative bid/ask spread of the ~ATM put expiring after the month end."""
import json
import numpy as np
import pandas as pd
from engine import data

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
q = pd.DataFrame([dict(date=m["date"], ndate=m["ndate"], ticker=x["ticker"], ret=x["ret"]) for m in M for x in m["picks"] if x.get("ret") is not None])
q = q[q.date >= "2023-01-01"].sample(15, random_state=0)
rows = []
for r in q.itertuples():
    d = pd.Timestamp(r.date)   # calendar month end (may be a weekend): entry = last chain session <= d
    try:
        ch = data.chain_eod(r.ticker, d.year)
    except Exception as e:
        rows.append((r.ticker, r.date, "err", np.nan, np.nan)); continue
    if ch is None or ch.empty:
        rows.append((r.ticker, r.date, "no chain", np.nan, np.nan)); continue
    cd = pd.to_datetime(ch.date)
    c = ch[(cd == cd[(cd <= d) & (cd > d - pd.Timedelta(days=4))].max()) & (ch.right == "P") & (pd.to_datetime(ch.expiration) >= pd.Timestamp(r.ndate))]
    if c.empty:
        rows.append((r.ticker, r.date, "no puts that day", np.nan, np.nan)); continue
    c = c[pd.to_datetime(c.expiration) == pd.to_datetime(c.expiration).min()]
    b = data.bars(r.ticker, "2022-12-01").close
    b.index = pd.DatetimeIndex(b.index).tz_localize(None).normalize()
    s = b.asof(d)
    k = c.iloc[(c.strike - s).abs().argmin()]
    mid = (k.bid + k.ask) / 2
    rows.append((r.ticker, r.date, "ok", (k.ask - k.bid) / mid if mid > 0 else np.nan, k.ask / s if s else np.nan))
df = pd.DataFrame(rows, columns=["tk", "date", "status", "spread", "ask_pct_spot"])
print(df.status.value_counts().to_string(), flush=True)
ok = df[df.status == "ok"]
print(f"ok {len(ok)}/15: ATM put rel spread median {ok.spread.median():.2f}, p75 {ok.spread.quantile(0.75):.2f}; ask/spot median {ok.ask_pct_spot.median():.3f}", flush=True)
print(df.to_string(), flush=True)
