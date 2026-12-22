"""Flagship picks that report earnings inside the holding month (EODHD report date in (formation, next formation]) vs
picks that don't: mean month return, and a veto moving reporters' weight into SPY that month (or only reporters with a
negative last surprise). Same monthly frame as fip_veto (history basket_ret baseline)."""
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

nd = {m["date"]: m["ndate"] for m in M}
E = {}
for tk in q.ticker.unique():
    try:
        E[tk] = data.earnings(tk).assign(d=lambda x: pd.to_datetime(x.report_date)).sort_values("d")
    except Exception:
        E[tk] = None


def rep(r):
    e = E[r.ticker]
    if e is None or e.empty:
        return np.nan, np.nan
    a, b = pd.Timestamp(r.date), pd.Timestamp(nd[r.date])
    past = e[e.d < a].surprise_pct.dropna()   # a report on the formation day may land after the close
    return float(((e.d > a) & (e.d <= b)).any()), (past.iloc[-1] if len(past) else np.nan)


q[["rep", "last_surp"]] = [rep(r) for r in q.itertuples()]
print(f"picks {len(q)}, with earnings history {q.rep.notna().sum()}, reporting in month {int(q.rep.sum())}")
for per, m in (("all", q.date > "1900"), ("2016-2020", q.date <= "2020-12-31"), ("2021+", q.date > "2020-12-31")):
    z = q[m]
    print(f"  {per:9} reporters n {int((z.rep == 1).sum())} ret {z[z.rep == 1].ret.mean():+.4f} | non n {int((z.rep == 0).sum())} "
          f"ret {z[z.rep == 0].ret.mean():+.4f} | unknown n {int(z.rep.isna().sum())} ret {z[z.rep.isna()].ret.mean():+.4f}")
for name, bad in (("reporters", q.rep == 1), ("reporters, last surprise < 0", (q.rep == 1) & (q.last_surp < 0)),
                  ("non-reporters", q.rep == 0)):
    veto = base + q[bad].assign(d=lambda z: z.w * (z.spy - z.ret)).groupby("date").d.sum().reindex(base.index).fillna(0)
    print(f"{name}: vetoed {bad.sum()}/{len(q)}")
    for per, sl in (("all", slice(None)), ("2016-2020", slice(None, "2020-12-31")), ("2021+", slice("2021-01-01", None))):
        for nm, r in (("baseline", base), ("veto", veto)):
            z = r.set_axis(pd.to_datetime(r.index)).sort_index()[sl]
            # formation-labelled: month i is realised at label i+1, base 1 at the first label (CAGR / DD need the base)
            eq = (1 + z).cumprod().set_axis(pd.DatetimeIndex(list(z.index[1:]) + [z.index[-1] + pd.DateOffset(months=1)]))
            st = stats(pd.concat([pd.Series([1.0], [z.index[0]]), eq]))
            print(f"  {per:9} {nm:8} CAGR {st['cagr']:+.1%} Sharpe {z.mean() / z.std() * 12 ** .5:.2f} DD {st['max_dd']:+.1%}", flush=True)
