"""Flagship entry delay: each pick bought k sessions after the formation close (k = 0, 1, 2, 3, 5) and held to the next
formation, adj_close; SPY bought on the same day for the excess. k = 0 rebuilt from bars is checked against the history's
ret. Books use the history's weights and exposure, picks without bars keep their history ret. Live execution guide."""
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


def rk(c, d, k):
    if c.empty:
        return np.nan
    a, b = pd.Timestamp(d), pd.Timestamp(nd[d])
    i = c.index.searchsorted(a, "right") - 1 + k
    if i < 0 or i >= len(c) or c.index[-1] < b or c.index[i] >= b:
        return np.nan
    return c.asof(b) / c.iloc[i] - 1


for k in (0, 1, 2, 3, 5):
    q[f"r{k}"] = [rk(P[r.ticker], r.date, k) for r in q.itertuples()]
    q[f"s{k}"] = q.date.map(lambda d: rk(P["SPY"], d, k))
ok = q.r0.notna()
print(f"picks {len(q)}, with bars {ok.sum()}; rebuilt k=0 vs history ret corr {q[ok].r0.corr(q[ok].ret):.3f}, mean {q[ok].r0.mean():+.4f} vs {q[ok].ret.mean():+.4f}")
for k in (0, 1, 2, 3, 5):
    x = q[ok][f"r{k}"] - q[ok][f"s{k}"]
    r = q[f"r{k}"].where(q[f"r{k}"].notna(), q.ret)
    b = (q.w * r).groupby(q.date).sum()
    line = []
    for per, sl in (("all", slice(None)), ("2016-2020", slice(None, "2020-12-31")), ("2021+", slice("2021-01-01", None))):
        s = b.set_axis(pd.to_datetime(b.index)).sort_index()[sl]
        st = stats(pd.concat([pd.Series(1.0, [s.index[0] - pd.DateOffset(months=1)]), (1 + s).cumprod()]))   # base 1.0 a month earlier: keep month one
        line.append(f"{per} {st['cagr']:+.1%} / {s.mean() / s.std() * 12 ** .5:.2f} / {st['max_dd']:+.1%}")
    print(f"  k={k}: pick mean {q[ok][f'r{k}'].mean():+.4f} excess {x.mean():+.4f} | " + " | ".join(line), flush=True)
