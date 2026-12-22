"""Flagship veto by frog-in-the-pan information discreteness (Da, Gurun, Warachka 2014): ID = sign(PRET) x (% negative
days - % positive days) over the 12-1 month window before formation. High ID = past return came in a few jumps. Picks
in the top ID tercile (of all picks, fixed cut) or with ID > 0 have their weight moved into SPY that month (same frame
as reverse_split_veto). Also prints mean pick month return by ID tercile."""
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
base = pd.Series({m["date"]: m["basket_ret"] * m["exposure"] for m in M})   # same exposure as the scaled pick weights
q["spy"] = q.date.map(spyr).astype(float)


def fid(c, d):
    w = c[(c.index <= d - pd.DateOffset(months=1)) & (c.index > d - pd.DateOffset(months=12))]
    if len(w) < 150:
        return np.nan
    r = w.pct_change().dropna()
    return np.sign(w.iloc[-1] / w.iloc[0] - 1) * ((r < 0).mean() - (r > 0).mean())


P = {}
for tk in q.ticker.unique():
    try:
        P[tk] = prices(tk, 2014)['adj_close']
    except Exception:
        P[tk] = pd.Series(dtype=float)
q["id"] = [fid(P[r.ticker], pd.Timestamp(r.date)) if len(P[r.ticker]) else np.nan for r in q.itertuples()]
print(f"picks {len(q)}, with ID {q.id.notna().sum()}")
q["t3"] = pd.qcut(q.id, 3, labels=["continuous", "mid", "discrete"])
print(q.groupby("t3", observed=True).agg(n=("ret", "size"), ret=("ret", "mean"), spy=("spy", "mean"), id=("id", "mean")))
for d0 in ("2016-2020", "2021+"):
    z = q[(q.date <= "2020-12-31") if d0 == "2016-2020" else (q.date > "2020-12-31")]
    print(d0, z.groupby("t3", observed=True).ret.mean().round(4).to_dict())
for name, bad in (("top ID tercile", q.t3 == "discrete"), ("ID > 0", q.id > 0)):
    veto = base + q[bad].assign(d=lambda z: z.w * (z.spy - z.ret)).groupby("date").d.sum().reindex(base.index).fillna(0)
    print(f"{name}: vetoed {bad.sum()}/{len(q)}")
    for per, sl in (("all", slice(None)), ("2016-2020", slice(None, "2020-12-31")), ("2021+", slice("2021-01-01", None))):
        for nm, r in (("baseline", base), ("veto", veto)):
            z = r.set_axis(pd.to_datetime(r.index))[sl]
            # formation-labelled: month i is realised at label i+1, base 1 at the first label (CAGR / DD need the base)
            eq = (1 + z).cumprod().set_axis(pd.DatetimeIndex(list(z.index[1:]) + [z.index[-1] + pd.DateOffset(months=1)]))
            st = stats(pd.concat([pd.Series([1.0], [z.index[0]]), eq]))
            print(f"  {per:9} {nm:8} CAGR {st['cagr']:+.1%} Sharpe {z.mean() / z.std() * 12 ** .5:.2f} DD {st['max_dd']:+.1%}", flush=True)
