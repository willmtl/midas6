"""Flagship intra-month stop-loss per pick: exit at the first close at or below -s from the entry close (fixed) or from
the running peak close (trailing), proceeds to cash (0) until the next formation. s = 10/15/20/25%. Paths from adj_close
between formation and ndate; picks without bars keep their history ret. Same exposure-scaled book as entry_delay."""
import json
import pandas as pd
from engine import data
from engine.metrics import stats

import numpy as np
from engine.experiments.auditor_scan import prices
M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
q = pd.DataFrame([dict(date=m["date"], ticker=x["ticker"], ret=x["ret"], w=x["weight"], expo=m["exposure"]) for m in M for x in m["picks"] if x.get("ret") is not None])
q["w"] = q.w / q.groupby("date").w.transform("sum") * q.expo
spyr = {m["date"]: m["spy_ret"] for m in M}
base = pd.Series({m["date"]: m["basket_ret"] for m in M})
q["spy"] = q.date.map(spyr).astype(float)

nd = {m["date"]: m["ndate"] for m in M}
P = {}
for tk in list(q.ticker.unique()) + ["SPY"]:
    try:
        P[tk] = prices(tk, 2014)['adj_close']
    except Exception:
        P[tk] = pd.Series(dtype=float)


def path(c, d):
    a, b = pd.Timestamp(d), pd.Timestamp(nd[d])
    if c.empty or c.index[-1] < b or c.index[0] > a:
        return None
    x = c[c.index[c.index.searchsorted(a, "right") - 1]:b]
    return x / x.iloc[0]


def stopped(p, s, trail):
    if p is None:
        return np.nan
    ref = p.cummax() if trail else 1
    hit = p <= ref * (1 - s)
    return (p[hit].iloc[0] if hit.any() else p.iloc[-1]) - 1


q["p"] = [path(P[r.ticker], r.date) for r in q.itertuples()]
ok = q.p.notna()
q["r0"] = [stopped(p, 9, 0) for p in q.p]
print(f"picks {len(q)}, with bars {ok.sum()}; rebuilt vs history ret corr {q[ok].r0.corr(q[ok].ret):.3f}")
V = {"no stop": q.r0}
for s in (0.10, 0.15, 0.20, 0.25):
    for trail in (0, 1):
        V[f"{'trail' if trail else 'fixed'} {s:.0%}"] = pd.Series([stopped(p, s, trail) for p in q.p], q.index)
for name, r in V.items():
    rr = r.where(ok, q.ret)
    hit = (rr != q.r0.where(ok, q.ret)).mean() * 100
    z = (q.w * rr).groupby(q.date).sum()
    z.index = pd.to_datetime(z.index)
    out = []
    for sl in (slice(None), slice(None, "2020-12-31"), slice("2021-01-01", None)):
        rr = z[sl]   # base 1.0 a month before the first return: stats() measures from the first level, keep month one
        st = stats(pd.concat([pd.Series(1.0, [rr.index[0] - pd.DateOffset(months=1)]), (1 + rr).cumprod()]))
        out.append(f"{st['cagr'] * 100:6.1f} / {z[sl].mean() / z[sl].std() * np.sqrt(12):.2f} / {st['max_dd'] * 100:6.1f}")
    print(f"  {name:12s} stopped {hit:4.1f}%  {' | '.join(out)}", flush=True)
print("[all | 2016-2020 | 2021+] cagr / monthly sharpe / max dd (monthly)")
