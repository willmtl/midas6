"""Chen, Hong & Stein 2001 (JFE, "Forecasting crashes"): detrended turnover (6-month mean volume over the prior 18-month
mean) forecasts negative skewness and, per their follow-ups, lower returns. No shares outstanding here, so log volume
ratios (log of the 126-day mean / the 378-day mean before it). On the flagship history picks (akbas_flagship_veto.py
pattern): pick excess return vs SPY and next-month daily-return skewness by detrended-turnover quintile (quintiles
over all picks, descriptive), then a veto of picks above a fixed cut (0.3 and 0.5) swapped for SPY.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/chs_flagship.py"""
import json
import numpy as np
import pandas as pd
from engine import data
from engine.metrics import stats
from engine.experiments.auditor_scan import prices

M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
q = pd.DataFrame([dict(date=m["date"], ndate=m["ndate"], ticker=x["ticker"], ret=x["ret"], w=x["weight"])
                  for m in M for x in m["picks"] if x.get("ret") is not None])
q["w"] = q.w / q.groupby("date").w.transform("sum")
dt, sk = [], []
for r in q.itertuples():
    try:
        b = pd.concat([prices(r.ticker, int(r.date[:4]) - k) for k in (2, 1)]).groupby(level=0).last()
        b2 = prices(r.ticker, int(r.ndate[:4]))
        v = (b.volume * b.close / b.adj_close)[:r.date]
        dt.append(np.log(v.iloc[-126:].mean() / v.iloc[-504:-126].mean()) if len(v) >= 400 else np.nan)
        nx = b2.adj_close.pct_change()[pd.Timestamp(r.date) + pd.Timedelta(days=1):r.ndate]
        sk.append(nx.skew() if len(nx) >= 15 else np.nan)
    except Exception:
        dt.append(np.nan), sk.append(np.nan)
q["dt"], q["sk"] = dt, sk
spyr = {m["date"]: m["spy_ret"] for m in M}
q["ex"] = q.ret - q.date.map(spyr)
print(f"picks {len(q)}, with detrended turnover {q.dt.notna().sum()}, median {q.dt.median():+.2f}")
for k, g in q.dropna(subset=["dt"]).groupby(pd.qcut(q.dt, 5, labels=False)):
    print(f"  Q{k + 1} <=2020 {g.ex[g.date < '2021'].mean() * 100:+.2f}% 2021+ {g.ex[g.date >= '2021'].mean() * 100:+.2f}%")
    print(f"  Q{k + 1} dt {g.dt.min():+.2f}..{g.dt.max():+.2f} n {len(g)} excess {g.ex.mean() * 100:+.2f}% "
          f"(t {g.ex.mean() / g.ex.std() * len(g) ** .5:+.1f}) next-month skew {g.sk.mean():+.2f} worst {g.ex.min() * 100:+.0f}%")
base = pd.Series({m["date"]: m["basket_ret"] for m in M})
for cut in (0.3, 0.5, -0.26, -0.05):   # negative cuts: the reverse, veto low detrended turnover
    x = q[q.dt > cut] if cut > 0 else q[q.dt < cut]
    veto = base + x.assign(d=lambda z: z.w * (z.date.map(spyr) - z.ret)).groupby("date").d.sum().reindex(base.index).fillna(0)
    print(f"\nveto dt {'>' if cut > 0 else '<'} {cut}: {len(x)} picks")
    for per, sl in (("2016-2020", slice(None, "2020-12-31")), ("2021+", slice("2021-01-01", None))):
        for name, r in (("baseline", base), ("veto", veto)):
            z = r.set_axis(pd.to_datetime(r.index))[sl]
            st = stats(pd.concat([pd.Series(1.0, [z.index[0] - pd.DateOffset(months=1)]), (1 + z).cumprod()]))   # base 1.0 a month earlier: keep month one
            print(f"  {per} {name:8} CAGR {st['cagr']:+.1%} Sharpe {z.mean() / z.std() * 12 ** .5:.2f} DD {st['max_dd']:+.1%}")
