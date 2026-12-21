"""Flagship picks as 1-month ATM calls instead of shares: modelled upper bound (no chains for small caps). Premium =
Black-Scholes with IV = m x realised 60-session vol at formation, T = holding days / 252, r = 0; payoff max(ret, 0) at
month end (ret = the pick's official month return). A premium budget b of each pick's weight buys calls, the rest is cash.
Monthly frame, official weights x exposure; picks without 60 sessions of bars stay in shares."""
import json
from math import erf

import numpy as np
import pandas as pd

from engine import data
from engine.experiments.auditor_scan import prices
from engine.metrics import stats

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
q = pd.DataFrame([dict(date=m["date"], nd=m["ndate"], ticker=x["ticker"], ret=x["ret"], w=x["weight"], expo=m["exposure"])
                  for m in M for x in m["picks"] if x.get("ret") is not None])
q["w"] = q.w / q.groupby("date").w.transform("sum") * q.expo
dates = sorted(q.date.unique())


def rv(tk, d):
    try:
        c = prices(tk, 2014).adj_close.loc[:pd.Timestamp(d)]
    except Exception:
        return np.nan
    if len(c) < 61 or c.index[-1] < pd.Timestamp(d) - pd.Timedelta(days=5):
        return np.nan
    return np.log(c).diff().iloc[-60:].std() * np.sqrt(252)


q["rv"] = [rv(r.ticker, r.date) for r in q.itertuples()]
q["T"] = np.busday_count(pd.to_datetime(q.date).values.astype("M8[D]"), pd.to_datetime(q.nd).values.astype("M8[D]")) / 252
print(f"picks {len(q)}, with rv {q.rv.notna().sum()}, median rv {q.rv.median():.2f}", flush=True)


def show(nm, r):
    r = r.copy()
    r.index = pd.to_datetime(r.index)
    out = []
    for sl in (slice(None), slice(None, "2020-12-31"), slice("2021-01-01", None)):
        rr = r[sl]   # base 1.0 a month before the first return: stats() measures from the first level, keep month one
        st = stats(pd.concat([pd.Series(1.0, [rr.index[0] - pd.DateOffset(months=1)]), (1 + rr).cumprod()]))
        out.append(f"{st['cagr'] * 100:6.1f} / {rr.mean() / rr.std() * np.sqrt(12):.2f} / {st['max_dd'] * 100:6.1f}")
    print(f"  {nm:20s} {' | '.join(out)}", flush=True)


book = lambda r: (q.w * r).groupby(q.date).sum().reindex(dates).fillna(0)
show("shares", book(q.ret))
for m in (1.0, 1.2, 1.5):
    s = q.rv * m * np.sqrt(q["T"])
    c = s.apply(lambda v: erf(v / 2 / 2 ** 0.5))   # ATM call premium / spot, r = 0
    cr = q.ret.clip(lower=0) / c - 1   # return on premium
    print(f"  IV x{m}: median premium {c.median() * 100:.1f}% of spot, mean call return {cr.mean() * 100:+.0f}%, hit {(q.ret > 0)[c.notna()].mean():.2f}", flush=True)
    for b in (0.1, 0.2, 0.3):
        show(f"IV x{m} budget {b}", book((b * cr).where(c.notna(), q.ret)))
print("[all | 2016-2020 | 2021+] cagr / monthly sharpe / max dd (monthly)")
