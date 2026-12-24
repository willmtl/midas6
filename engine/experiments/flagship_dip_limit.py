"""Flagship buy-the-dip add-on, realism check of flagship_dip_add: add a x the original weight when the pick falls -d
from its entry close, (1) at the first close at or below -d, or (2) by a resting limit buy at -d from the next session
(fill at the open if it gaps below, else at the limit when the low reaches it); held to the next formation, borrow 5%/yr
on the added weight for the sessions held. Adjusted OHLC. Picks without bars (mostly delisted): the add fills at -d when the history mae (worst in-month drop) reaches -d."""
import json
import pandas as pd
from engine import data
from engine.metrics import stats

import numpy as np
from engine.experiments.auditor_scan import prices
M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
q = pd.DataFrame([dict(date=m["date"], ticker=x["ticker"], ret=x["ret"], w=x["weight"], expo=m["exposure"], mae=x.get("mae")) for m in M for x in m["picks"] if x.get("ret") is not None])
q["w"] = q.w / q.groupby("date").w.transform("sum") * q.expo
spyr = {m["date"]: m["spy_ret"] for m in M}
base = pd.Series({m["date"]: m["basket_ret"] for m in M})
q["spy"] = q.date.map(spyr).astype(float)

nd = {m["date"]: m["ndate"] for m in M}
P = {}
for tk in list(q.ticker.unique()) + []:
    try:
        P[tk] = prices(tk, 2014)[['adj_open', 'adj_low', 'adj_close']]
    except Exception:
        P[tk] = pd.DataFrame()


def path(c, d):
    a, b = pd.Timestamp(d), pd.Timestamp(nd[d])
    if c.empty or c.index[-1] < b or c.index[0] > a:
        return None
    x = c[c.index[c.index.searchsorted(a, "right") - 1]:b]
    return x / x.adj_close.iloc[0]


def stopped(p, d, a, lim=0):
    if p is None:
        return np.nan
    y, end = p.iloc[1:], p.adj_close.iloc[-1]
    hit = (y.adj_low <= 1 - d) if lim else (y.adj_close <= 1 - d)
    if not hit.any():
        return end - 1
    i = hit.values.argmax()
    px = min(y.adj_open.iloc[i], 1 - d) if lim else y.adj_close.iloc[i]
    return end - 1 + a * (end / px - 1 - 0.05 / 252 * (len(y) - i))


q["p"] = [path(P[r.ticker], r.date) for r in q.itertuples()]
ok = q.p.notna()
q["r0"] = [stopped(p, 9, 0) for p in q.p]
print(f"picks {len(q)}, with bars {ok.sum()}; rebuilt vs history ret corr {q[ok].r0.corr(q[ok].ret):.3f}")
import os
LEV = float(os.environ.get("TP_LEV", 1))
V = {"no add": q.r0}
for d in (0.08, 0.10, 0.12, 0.15):
    for add in (0.5, 1):
        for lim in (0, 1):
            alt = q.ret + np.where(q.mae <= -d, add * ((1 + q.ret) / (1 - d) - 1 - 0.05 / 24), 0)   # no-bar picks: mae says if the limit filled
            V[f"{'lim' if lim else 'cls'} {d:.0%} +{add}"] = pd.Series([stopped(p, d, add, lim) for p in q.p], q.index).where(ok, alt)
for name, r in V.items():
    rr = r.where(r.notna(), q.ret)
    hit = (rr != q.r0.where(ok, q.ret)).mean() * 100
    z = (q.w * rr).groupby(q.date).sum()
    if LEV != 1:   # levered, borrow at 5%/yr on the part over 1
        z = LEV * z - max(LEV - 1, 0) * 0.05 / 12
    z.index = pd.to_datetime(z.index)
    out = []
    for sl in (slice(None), slice(None, "2020-12-31"), slice("2021-01-01", None)):
        e = pd.concat([pd.Series(1.0, [z[sl].index[0] - pd.DateOffset(months=1)]), (1 + z[sl]).cumprod()])   # base 1 so stats keeps the first month
        st = stats(e)
        out.append(f"{st['cagr'] * 100:6.1f} / {z[sl].mean() / z[sl].std() * np.sqrt(12):.2f} / {st['max_dd'] * 100:6.1f}")
    print(f"  {name:12s} stopped {hit:4.1f}%  {' | '.join(out)}", flush=True)
print("[all | 2016-2020 | 2021+] cagr / monthly sharpe / max dd (monthly)")
