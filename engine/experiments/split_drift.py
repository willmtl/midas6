"""Post-split drift (Ikenberry, Rankine & Stice 1996, JFQA; Desai & Jain 1997, JB): stocks that split forward keep
outperforming for a year. Polygon market-wide splits (execution dates; announcement dates are not in the data, so
the trade enters at the close of the first split-adjusted day, after the announcement pop). Forward splits
(ratio >= 1.5) of top-500-by-dollar-volume members (pairs_ggr.py universe) 2017-2026. Abnormal return vs SPY and vs
the equal-weight live members in the same prior-252-day-return decile (split stocks have run up; momentum control),
over 21 / 63 / 126 / 252 days. Mean %, t (events overlap: effective n capped at the non-overlapping h-day windows spanned) [all | <=2021 | 2022+].
Calendar-time book: hold each split stock 126 days, equal weight, minus the matched decile, monthly Sharpe.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/split_drift.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices

TOP = 500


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
        bf, b = b, b[b.index < f'{y + 1}-01-01']   # membership = year y; prices kept past it (a cut at year-end dropped later-year leavers' events)
        if len(b) < 260 or b.index[-1] < pd.Timestamp(f'{y}-01-31'):
            continue
        for k, s in (('c', bf.adj_close),):
            cols.setdefault(k, {}).setdefault(tk, []).append(s)
        cols.setdefault('live', {}).setdefault(tk, []).append(pd.Series(True, b[f'{y}':].index))
P = {k: pd.DataFrame({tk: pd.concat(v).groupby(level=0).last() for tk, v in d.items()}).sort_index() for k, d in cols.items()}
c = P['c']['2016':]
live = P['live'].reindex(c.index).fillna(False).astype(bool)
spy = data.bars('SPY', '2016-01-01').adj_close.reindex(c.index)
S = pd.DataFrame(data._polygon("/v3/reference/splits", **{"execution_date.gte": "2017-01-01"}, limit=1000))
S = S[(S.split_to / S.split_from >= 1.5) & S.ticker.isin(c.columns)]
dec = c.pct_change(252, fill_method=None).where(live).rank(axis=1, pct=True).mul(10).clip(upper=9.99).floordiv(1)
r = c.pct_change(fill_method=None).shift(-1)   # r[t] = close t -> t+1
ctrl = pd.DataFrame({k: r.where(live & (dec == k)).mean(1) for k in range(10)})
ev = []
for _, e in S.iterrows():
    i = c.index.searchsorted(pd.Timestamp(e.execution_date))
    if i >= len(c) or not live.iat[i, c.columns.get_loc(e.ticker)] or np.isnan(dec.iat[i, c.columns.get_loc(e.ticker)]):
        continue
    k = int(dec.iat[i, c.columns.get_loc(e.ticker)])
    row = dict(d=c.index[i], tk=e.ticker, k=k)
    for h in (21, 63, 126, 252):
        if i + h >= len(c):
            continue
        rs = r[e.ticker].iloc[i:i + h]
        if rs[rs.index < c[e.ticker].last_valid_index()].isna().any():
            continue
        rs = rs.fillna(0)   # delisted inside the window: cash after its last close (was dropped: survivorship)
        row[f'spy{h}'] = (1 + rs).prod() - spy.iat[i + h] / spy.iat[i]
        row[f'm{h}'] = (1 + rs).prod() - (1 + ctrl[k].iloc[i:i + h]).prod()
    ev.append(row)
E = pd.DataFrame(ev).set_index('d').sort_index()
print(f"forward splits in universe {len(E)}, prior-252d decile mean {E.k.mean():.1f} (4.5 = average)")


def tev(s, h):   # event windows overlap in calendar time: effective n capped at the non-overlapping h-day windows spanned
    if len(s) < 3:
        return np.nan
    span = c.index.get_loc(s.index[-1]) - c.index.get_loc(s.index[0]) + h
    return s.mean() / s.std() * min(len(s), max(span / h, 1)) ** .5


for h in (21, 63, 126, 252):
    for b in ('spy', 'm'):
        x = E[f'{b}{h}'].dropna()
        print(f"  {h:3d}d vs {'SPY' if b == 'spy' else 'momentum decile':15s} n {len(x):3d} " + ' | '.join(
            f"{s.mean() * 100:+5.2f}% t {tev(s, h):+.1f}" for s in (x, x[:'2021'], x['2022':])))
W = pd.DataFrame(0.0, c.index, c.columns)
X = pd.Series(0.0, c.index)
n = pd.Series(0.0, c.index)
for d, e in E.iterrows():
    i = c.index.get_loc(d)
    W.iloc[i:i + 126, c.columns.get_loc(e.tk)] += 1
    X.iloc[i:i + 126] += ctrl[e.k].iloc[i:i + 126].fillna(0).values
book = ((W * r.fillna(0)).sum(1) - X) / W.sum(1).replace(0, np.nan)
m = (1 + book.fillna(0)).resample('ME').prod() - 1
m = m['2017':]
if c.index[-1] < c.index[-1] + pd.offsets.BMonthEnd(0):   # data ends mid-month: drop the partial last month
    m = m.iloc[:-1]
print("calendar-time 126d book minus matched decile, monthly: " + ' | '.join(
    f"{s.mean() * 100:+.2f}%/mo t {s.mean() / s.std() * len(s) ** .5:+.1f} Shp {s.mean() / s.std() * 12 ** .5:.2f}" for s in (m, m[:'2021'], m['2022':])))
