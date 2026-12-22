"""Days to cover in the cross-section (Hong, Li, Ni, Scheinkman & Yan 2016, "Days to cover and stock returns"): short
interest / average daily volume measures the cost of shorting better than short interest alone; high-DTC stocks
underperform. Top 500 by dollar volume (pairs_ggr.py universe), FINRA short interest twice a month (cached Polygon
dump, 2017-12..2026-11, see short_interest_index.py), each settlement used 8 trading days later (publication lag).
Every settlement: DTC quintiles among that year's members, equal-weight return to the next signal date, low minus
high quintile (the paper's long-short), and the low-DTC quintile vs the equal-weight universe. Sharpe / mean per
half-month [all | <=2021 | 2022+]. Also short interest / ADV vs the plain short interest level within the vendor's own
DTC (the vendor DTC is the same ratio, so the second column is a check).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/dtc_cross.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices

TOP, LAG = 500, 8


def members(year):   # same as volume_batch.py
    for day in range(2, 12):
        g = data._polygon(f"/v2/aggs/grouped/locale/us/market/stocks/{year}-01-{day:02d}", adjusted="false")
        if g:
            break
    g = [r for r in g if r['T'].isalpha() and r['c'] >= 5]
    return [r['T'] for r in sorted(g, key=lambda r: -r['c'] * r['v'])[:TOP]]


cols = {}
for y in range(2017, 2027):
    for tk in members(y):
        try:
            b = prices(tk, y - 1)
        except Exception:
            continue
        b = b[b.index < f'{y + 1}-02-01']   # through next January: a December formation needs next month's return even if the name leaves the list
        if len(b) < 260 or b.index[-1] < pd.Timestamp(f'{y}-01-31'):
            continue
        for k, s in (('c', b.adj_close), ('v', b.volume * b.close / b.adj_close)):
            cols.setdefault(k, {}).setdefault(tk, []).append(s)
        cols.setdefault('live', {}).setdefault(tk, []).append(pd.Series(True, b[f'{y}':f'{y}'].index))
P = {k: pd.DataFrame({tk: pd.concat(v).groupby(level=0).last() for tk, v in d.items()}).sort_index() for k, d in cols.items()}
c = P['c']['2017':]
live = P['live'].reindex(c.index).fillna(False).astype(bool)
si = pd.read_json('engine/.cache/short_interest_polygon.jsonl', lines=True)
si = si[(si.avg_daily_volume > 0) & (si.short_interest > 0)]
dtc = si.pivot_table(index='settlement_date', columns='ticker', values='days_to_cover', aggfunc='last')
dtc.index = pd.to_datetime(dtc.index)
idx = c.index
sig = [idx[idx.searchsorted(d) + LAG] if idx.searchsorted(d) + LAG < len(idx) else None for d in dtc.index]
dtc = dtc[[s is not None for s in sig]]
dtc.index = [s for s in sig if s is not None]
dtc = dtc[~dtc.index.duplicated(keep='last')]
rows = []
for t0, t1 in zip(dtc.index[:-1], dtc.index[1:]):
    x = dtc.loc[t0].reindex(c.columns)[live.loc[t0]].dropna()
    r = (c.loc[t0:t1].ffill().iloc[-1] / c.loc[t0] - 1).reindex(x.index).dropna()   # delisted inside the period: exit at its last close
    x = x.reindex(r.index)
    if len(x) < 200:
        continue
    q = pd.qcut(x.rank(method='first'), 5, labels=False)
    rows.append(dict(d=t0, **{f'q{k + 1}': r[q == k].mean() for k in range(5)}, ew=r.mean(), n=len(x)))
R = pd.DataFrame(rows).set_index('d')
R['ls'], R['q1x'] = R.q1 - R.q5, R.q1 - R.ew
print(f"{len(R)} periods {R.index[0]:%Y-%m-%d}..{R.index[-1]:%Y-%m-%d}, median n {R.n.median():.0f}")


def one(s):
    return f"{s.mean() * 100:+.2f}% t {s.mean() / s.std() * len(s) ** .5:+.1f} Shp {s.mean() / s.std() * 24 ** .5:+.2f}"


print("per half-month [all | <=2021 | 2022+]")
for k in ['q1', 'q2', 'q3', 'q4', 'q5', 'ew', 'ls', 'q1x']:
    s = R[k]
    print(f"  {k:4s} " + ' | '.join(one(z) for z in (s, s[:'2021'], s['2022':])))
