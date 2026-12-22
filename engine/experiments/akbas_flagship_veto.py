"""Akbas 2016 "calm before the storm" (akbas_calm.py) as a flagship veto: a pick with earnings due inside the holding
month and calm volume at formation (log of the 10-day mean volume / the prior 50-day mean below the top-500 Q1 cut,
-0.31) is swapped for SPY that month (the late_filing.py veto pattern). Also the loud side (above +0.12, the Q5 cut)
for comparison. Volume is the formation-day window, not R-11..R-2 (the trade is monthly), so this is a looser version.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/akbas_flagship_veto.py"""
import json
import numpy as np
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.experiments.auditor_scan import prices

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
q = pd.DataFrame([dict(date=m["date"], ndate=m["ndate"], ticker=x["ticker"], ret=x["ret"], w=x["weight"], expo=m.get("exposure", 1))
                  for m in M for x in m["picks"] if x.get("ret") is not None])
q["w"] = q.w / q.groupby("date").w.transform("sum")   # basket_ret = sum(ret w) / sum(w), no exposure scaling (audit_flagship_doc.py)
pv, earn = [], []
for r in q.itertuples():
    try:
        b = prices(r.ticker, int(r.date[:4]) - 1)
        v = (b.volume * b.close / b.adj_close)[:r.date]
        pv.append(np.log(v.iloc[-10:].mean() / v.iloc[-60:-10].mean()) if len(v) >= 60 else np.nan)
    except Exception:
        pv.append(np.nan)
    try:
        e = pd.to_datetime(data.earnings(r.ticker).report_date)
        earn.append(((e > pd.Timestamp(r.date)) & (e <= pd.Timestamp(r.ndate))).any())
    except Exception:
        earn.append(None)
q["pv"], q["earn"] = pv, earn
print(f"picks {len(q)}, with volume {q.pv.notna().sum()}, earnings known {q.earn.notna().sum()}, earnings in month {int((q.earn == True).sum())}")
spyr = {m["date"]: m["spy_ret"] for m in M}
base = pd.Series({m["date"]: m["basket_ret"] for m in M})
for lab, bad in (("calm + earnings", (q.pv < -0.31) & (q.earn == True)), ("loud + earnings", (q.pv > 0.12) & (q.earn == True)),
                 ("calm, any", q.pv < -0.31)):
    x = q[bad]
    ex = x.ret - x.date.map(spyr)
    print(f"\n{lab}: {len(x)} picks, mean excess vs SPY {ex.mean() * 100:+.2f}% (t {ex.mean() / ex.std() * len(ex) ** .5:+.1f}); "
          f"others {(q.ret - q.date.map(spyr))[~bad].mean() * 100:+.2f}%")
    veto = base + x.assign(d=lambda z: z.w * (z.date.map(spyr) - z.ret)).groupby("date").d.sum().reindex(base.index).fillna(0)
    for per, sl in (("2016-2020", slice(None, "2020-12-31")), ("2021+", slice("2021-01-01", None))):
        for name, r in (("baseline", base), ("veto", veto)):
            z = r.set_axis(pd.to_datetime(r.index))[sl]
            st = stats(pd.concat([pd.Series(1.0, [z.index[0] - pd.DateOffset(months=1)]), (1 + z).cumprod()]))   # base 1.0 a month earlier: keep month one
            print(f"  {per} {name:8} CAGR {st['cagr']:+.1%} Sharpe {z.mean() / z.std() * 12 ** .5:.2f} DD {st['max_dd']:+.1%}")
