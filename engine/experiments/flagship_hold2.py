"""Flagship holding period: does a pick keep working in its second month? r2 = adj_close return from the next
formation date to the one after (picks without bars dropped from month 2; delisted inside month 2 = last close). Books: 1-month (history basket_ret), and a
2-month overlapping book = half this month's basket + half last month's picks in their 2nd month (same weights and
exposure), plus the mean month-2 excess vs SPY."""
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
dates = sorted(nd)
P = {}
for tk in q.ticker.unique():
    try:
        P[tk] = prices(tk, 2014)['adj_close']
    except Exception:
        P[tk] = pd.Series(dtype=float)
LAST = max(c.index[-1] for c in P.values() if len(c))   # data end


def r2(r):
    c, i = P[r.ticker], dates.index(r.date)
    if c.empty or i + 1 >= len(dates):
        return np.nan
    a, b = pd.Timestamp(nd[r.date]), pd.Timestamp(nd[dates[i + 1]])
    dead = a <= c.index[-1] < min(b, LAST) - pd.Timedelta(days=10)   # delisted in month 2: sold at the last close, not dropped
    if (c.index[-1] < b and not dead) or c.index[0] > a:
        return np.nan
    return c.asof(b) / c.asof(a) - 1


q["r2"] = [r2(r) for r in q.itertuples()]
q["nxt"] = q.date.map(lambda d: dates[dates.index(d) + 1] if dates.index(d) + 1 < len(dates) else None)
q["spy2"] = q.nxt.map(spyr).astype(float)
print(f"picks {len(q)}, with month-2 return {q.r2.notna().sum()}")
for per, m in (("all", q.date > "1900"), ("2016-2020", q.date <= "2020-12-31"), ("2021+", q.date > "2020-12-31")):
    z = q[m & q.r2.notna()]
    x = z.r2 - z.spy2
    print(f"  {per:9} month 1 {z.ret.mean():+.4f} | month 2 {z.r2.mean():+.4f}, vs SPY {x.mean():+.4f} t {x.mean() / x.std() * np.sqrt(len(x)):+.1f}")
z = q[q.r2.notna()]
old = (z.r2 * z.w).groupby(z.nxt).sum() / z.w.groupby(z.nxt).sum() * z.expo.groupby(z.nxt).first()
two = 0.5 * base + 0.5 * old.reindex(base.index).fillna(base)
for per, sl in (("all", slice(None)), ("2016-2020", slice(None, "2020-12-31")), ("2021+", slice("2021-01-01", None))):
    for nm, r in (("1-month", base), ("2-month overlap", two)):
        s = r.set_axis(pd.to_datetime(r.index)).sort_index()[sl]
        # formation-labelled: month i is realised at label i+1, base 1 at the first label (CAGR / DD need the base)
        eq = (1 + s).cumprod().set_axis(pd.DatetimeIndex(list(s.index[1:]) + [s.index[-1] + pd.DateOffset(months=1)]))
        st = stats(pd.concat([pd.Series([1.0], [s.index[0]]), eq]))
        print(f"  {per:9} {nm:15} CAGR {st['cagr']:+.1%} Sharpe {s.mean() / s.std() * 12 ** .5:.2f} DD {st['max_dd']:+.1%}", flush=True)
