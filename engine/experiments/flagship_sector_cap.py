"""Flagship sector concentration: share of a month's weight in its biggest sector ETF, Sharpe of concentrated vs spread
months, and a cap of k picks per sector ETF (keep the highest conviction, re-spread the weight). Monthly frame,
official weights x exposure."""
import json

import numpy as np
import pandas as pd

from engine import data
from engine.metrics import stats

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
q = pd.DataFrame([dict(date=m["date"], ticker=x["ticker"], etf=x.get("etf"), cv=x.get("conviction") or 0, ret=x["ret"],
                       w=x["weight"], expo=m["exposure"]) for m in M for x in m["picks"] if x.get("ret") is not None])
dates = sorted(q.date.unique())


def book(w):
    w = w / w.groupby(q.date).transform("sum") * q.expo
    return (w * q.ret).groupby(q.date).sum().reindex(dates).fillna(0)


def show(nm, r):
    r = r.set_axis(pd.to_datetime(r.index))
    out = []
    for sl in (slice(None), slice(None, "2020-12-31"), slice("2021-01-01", None)):
        rr = r[sl]   # base 1.0 a month before the first return: stats() measures from the first level, keep month one
        st = stats(pd.concat([pd.Series(1.0, [rr.index[0] - pd.DateOffset(months=1)]), (1 + rr).cumprod()]))
        out.append(f"{st['cagr'] * 100:6.1f} / {rr.mean() / rr.std() * np.sqrt(12):.2f} / {st['max_dd'] * 100:6.1f}")
    print(f"  {nm:16s} {' | '.join(out)}", flush=True)


ws = q.w / q.groupby("date").w.transform("sum")
top = ws.groupby([q.date, q.etf]).sum().groupby(level=0).max().reindex(dates)
b = book(q.w)
print(f"top-sector weight share: median {top.median():.2f}, months >= 0.5: {(top >= 0.5).sum()} of {len(top)}", flush=True)
for lo, hi in ((0, 0.34), (0.34, 0.5), (0.5, 0.99), (0.99, 1.01)):
    m = (top >= lo) & (top < hi)
    x = b[m.values]
    print(f"  top share {lo:.2f}-{hi:.2f}: months {len(x):3d}  mean {x.mean() * 100:+5.2f}%  Sharpe {x.mean() / x.std() * np.sqrt(12):.2f}", flush=True)
show("official", b)
rk = q.sort_values("cv", ascending=False).groupby(["date", "etf"]).cumcount().reindex(q.index)
for k in (1, 2, 3):
    show(f"cap {k}/sector", book(q.w.where(rk < k, 0)))
print("[all | 2016-2020 | 2021+] cagr / monthly sharpe / max dd (monthly)")
