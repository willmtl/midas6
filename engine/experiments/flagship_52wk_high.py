"""Flagship 52-week-high proximity (George-Hwang): close / max close of the prior 252 sessions at formation. Quintiles of
pick excess return vs SPY, then veto or overweight (x t) the picks nearest the high (top 20% by past picks only), or the
farthest. Monthly frame, official weights x exposure."""
import json

import numpy as np
import pandas as pd

from engine import data
from engine.experiments.auditor_scan import prices
from engine.metrics import stats

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
q = pd.DataFrame([dict(date=m["date"], ticker=x["ticker"], ret=x["ret"], w=x["weight"], expo=m["exposure"], spy=m["spy_ret"])
                  for m in M for x in m["picks"] if x.get("ret") is not None])


def prior(tk, d, n):
    try:
        c = prices(tk, 2014).adj_close.loc[:pd.Timestamp(d)]
    except Exception:
        return np.nan
    return c.iloc[-1] / c.iloc[-n:].max() if len(c) > n and c.index[-1] >= pd.Timestamp(d) - pd.Timedelta(days=5) else np.nan


for n in (252,):
    q[f"r{n}"] = [prior(r.ticker, r.date, n) for r in q.itertuples()]
q["ex"] = q.ret - q.spy
print(f"picks {len(q)}, with r252 {q.r252.notna().sum()}", flush=True)


def book(w):
    w = w / w.groupby(q.date).transform("sum") * q.expo
    return (w * q.ret).groupby(q.date).sum().reindex(sorted(q.date.unique())).fillna(0)


def show(nm, r):
    r = r.copy()
    r.index = pd.to_datetime(r.index)
    out = []
    for sl in (slice(None), slice(None, "2020-12-31"), slice("2021-01-01", None)):
        rr = r[sl]   # base 1.0 a month before the first return: stats() measures from the first level, keep month one
        st = stats(pd.concat([pd.Series(1.0, [rr.index[0] - pd.DateOffset(months=1)]), (1 + rr).cumprod()]))
        out.append(f"{st['cagr'] * 100:6.1f} / {rr.mean() / rr.std() * np.sqrt(12):.2f} / {st['max_dd'] * 100:6.1f}")
    print(f"  {nm:20s} {' | '.join(out)}", flush=True)


for n in (252,):
    k = q[f"r{n}"]
    qq = pd.qcut(k, 5, labels=False)
    for b in range(5):
        x = q.ex[qq == b]
        h = q.date[qq == b] < "2021"
        print(f"  r{n} q{b + 1}: n {len(x):3d}  excess {x.mean() * 100:+5.2f}%  t {x.mean() / x.std() * np.sqrt(len(x)):+.1f} | halves {x[h].mean() * 100:+.2f} / {x[~h].mean() * 100:+.2f}", flush=True)
show("official", book(q.w))
k = q.r252
for nm, sgn in (("near high", 1), ("far from high", -1)):
    thr = pd.Series({d: (sgn * k[q.date < d]).quantile(0.8) for d in q.date.unique()})   # past picks only
    sel = sgn * k > q.date.map(thr)
    print(f"  {nm} share {sel.mean():.2f}", flush=True)
    show(f"veto {nm}", book(q.w.where(~sel, 0)))
    for t in (1.5, 2):
        show(f"x{t} {nm}", book(q.w.where(~sel, q.w * t)))
print("[all | 2016-2020 | 2021+] cagr / monthly sharpe / max dd (monthly)")
