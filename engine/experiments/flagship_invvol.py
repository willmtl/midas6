"""Flagship basket sizing: inverse-volatility weights inside each month's picks (60-session daily vol before formation,
picks without history keep the month's median vol), the month's total exposure and conviction multiplier unchanged.
Variants: full 1/vol, sqrt (1/sqrt vol), and a cap at 2x / floor at 0.5x of the original weight. Rebuilt baseline =
sum(w * ret) per month, printed next to the history's basket_ret as a check."""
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

P = {}
for tk in q.ticker.unique():
    try:
        P[tk] = prices(tk, 2014)['adj_close']
    except Exception:
        P[tk] = pd.Series(dtype=float)


def vol(c, d):
    r = c[c.index < d].pct_change().dropna().tail(60)
    return r.std() if len(r) >= 40 else np.nan


q["vol"] = [vol(P[r.ticker], pd.Timestamp(r.date)) if len(P[r.ticker]) else np.nan for r in q.itertuples()]
print(f"picks {len(q)}, with vol {q.vol.notna().sum()}, median daily vol {q.vol.median():.3f}")
q["vol"] = q.vol.fillna(q.groupby("date").vol.transform("median")).fillna(q.vol.median())
book = lambda w: (w * q.ret).groupby(q.date).sum()
rebase = lambda x: x / x.groupby(q.date).transform("sum") * q.groupby("date").w.transform("sum")
V = {"rebuilt baseline": q.w,
     "1/vol": rebase(q.w / q.vol),
     "1/sqrt(vol)": rebase(q.w / np.sqrt(q.vol)),
     "1/vol capped 0.5-2x": rebase((q.w / q.vol).pipe(lambda x: rebase(x)).clip(q.w * 0.5, q.w * 2))}
print(f"history basket_ret vs rebuilt: corr {base.corr(book(q.w)):.4f}, mean {base.mean():.4f} vs {book(q.w).mean():.4f}")
for per, sl in (("all", slice(None)), ("2016-2020", slice(None, "2020-12-31")), ("2021+", slice("2021-01-01", None))):
    for nm, w in V.items():
        z = book(w).set_axis(pd.to_datetime(book(w).index)).sort_index()[sl]
        st = stats(pd.concat([pd.Series(1.0, [z.index[0] - pd.DateOffset(months=1)]), (1 + z).cumprod()]))   # base 1.0 a month earlier: keep month one
        print(f"  {per:9} {nm:20} CAGR {st['cagr']:+.1%} Sharpe {z.mean() / z.std() * 12 ** .5:.2f} DD {st['max_dd']:+.1%}", flush=True)
