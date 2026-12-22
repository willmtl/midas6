"""Flagship veto: a pick whose ticker had a reverse split in the N days before formation has its weight moved into SPY
for that month (same frame as late_filing's veto). N = 90 / 180 / 365. Splits from reverse_split.py's cache."""
import json
import pandas as pd
from engine import data
from engine.metrics import stats

sp = data._cached('splits_all', lambda: None)
rs = sp[sp.split_to < sp.split_from].assign(d=lambda x: pd.to_datetime(x.execution_date))
M = [m for m in json.load(open(data.ROOT / "studies/flagship_history.json"))["months"] if m.get("basket_ret") is not None]
q = pd.DataFrame([dict(date=m["date"], ticker=x["ticker"], ret=x["ret"], w=x["weight"], expo=m["exposure"]) for m in M for x in m["picks"] if x.get("ret") is not None])
q["w"] = q.w / q.groupby("date").w.transform("sum") * q.expo
spyr = {m["date"]: m["spy_ret"] for m in M}
base = pd.Series({m["date"]: m["exposure"] * m["basket_ret"] for m in M})   # official book; q.w carries the same exposure
q["spy"] = q.date.map(spyr).astype(float)
for days in (90, 180, 365):
    q["bad"] = [((rs.ticker == r.ticker) & (rs.d <= pd.Timestamp(r.date)) & (rs.d > pd.Timestamp(r.date) - pd.Timedelta(days=days))).any() for r in q.itertuples()]
    veto = base + q[q.bad].assign(d=lambda z: z.w * (z.spy - z.ret)).groupby("date").d.sum().reindex(base.index).fillna(0)
    b = q[q.bad]
    print(f"{days}d: vetoed picks {len(b)}/{len(q)}, their mean month ret {b.ret.mean():+.2%} vs SPY {b.spy.mean():+.2%}")
    for per, sl in (("2016-2020", slice(None, "2020-12-31")), ("2021+", slice("2021-01-01", None))):
        for name, r in (("baseline", base), ("veto", veto)):
            z = r.set_axis(pd.to_datetime(r.index))[sl]
            st = stats(pd.concat([pd.Series([1.0], [z.index[0] - pd.DateOffset(months=1)]), (1 + z).cumprod()]))   # base one month earlier: month one counts
            print(f"  {per} {name:8} CAGR {st['cagr']:+.1%} Sharpe {z.mean() / z.std() * 12 ** .5:.2f} DD {st['max_dd']:+.1%}", flush=True)
