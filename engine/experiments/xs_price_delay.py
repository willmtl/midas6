"""Price delay (Hou & Moskowitz 2005, RFS "Market frictions, price delay, and the cross-section of expected returns"): stocks
whose prices respond to market news with a lag earn a large premium. D1 = 1 - R2(restricted) / R2(full), from 52 weekly
returns regressed on the market's same-week return (restricted) and that plus 4 lagged weeks (full), market = equal-weight
top 500. Top 500 stocks by dollar volume (xs_cgo.py loader and quintile sort, Q5 = most delayed).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/xs_price_delay.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices

TOP, D = 500, 0.7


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
        b = b[b.index < f'{y + 1}-02-01']   # + January: next-month return of names that leave the universe
        if len(b) < 260 or b.index[-1] < pd.Timestamp(f'{y}-01-31'):
            continue
        for k, s in (('c', b.adj_close), ('v', b.volume * b.close / b.adj_close)):
            cols.setdefault(k, {}).setdefault(tk, []).append(s)
        cols.setdefault('live', {}).setdefault(tk, []).append(pd.Series(True, b[f'{y}':f'{y}'].index))   # member in year y only
P = {k: pd.DataFrame({tk: pd.concat(v).groupby(level=0).last() for tk, v in d.items()}).sort_index() for k, d in cols.items()}
c = P['c']['2016':]
live = P['live'].reindex(c.index).fillna(False).astype(bool)
r = c.pct_change(fill_method=None)
spy = data.bars('SPY', '2016-01-01').adj_close.pct_change().reindex(c.index)
rm = r.where(live).mean(1)
mon = c.index.to_period('M')

rw = (1 + r.where(live)).resample('W-FRI').prod(min_count=1) - 1
mw = (1 + rm).resample('W-FRI').prod() - 1
L = pd.concat([mw.shift(k) for k in range(5)], axis=1).values


def r2(X, Y):
    X = np.column_stack([np.ones(len(X)), X])
    e = Y - X @ np.linalg.lstsq(X, Y, rcond=None)[0]
    return 1 - (e ** 2).sum(0) / ((Y - Y.mean(0)) ** 2).sum(0)


D = {}
for m in pd.period_range('2017-01', mon[-1], freq='M'):
    w = rw.index[(rw.index <= m.to_timestamp(how='end')) & (rw.index > m.to_timestamp(how='end') - pd.Timedelta(weeks=52))]
    i = rw.index.get_indexer(w)
    if len(w) < 50 or i[0] < 4:
        continue
    Y = rw.iloc[i]
    Y = Y.loc[:, Y.notna().all()]
    D[m] = pd.Series(1 - r2(L[i, :1], Y.values) / r2(L[i], Y.values), Y.columns)
SIGS = {'price delay D1 (Q5 = delayed)': pd.DataFrame(D).T}
nxt = (1 + r).groupby(mon).prod() - 1
if c.index[-1] < c.index[-1] + pd.offsets.BMonthEnd(0):   # data ends mid-month: no partial last month as a full one
    nxt = nxt.iloc[:-1]
nxt = nxt.shift(-1).where(live.groupby(mon).last())   # members at formation; leavers / mid-month delistings keep their return
alive = live.groupby(mon).last()
print("Q1 = low signal; mean next-month return %  [all | <=2021 | 2022+]")
for lab, sig in SIGS.items():
    sig = sig.where(alive)
    q = sig.rank(axis=1, pct=True).mul(5).clip(upper=4.999).floordiv(1)
    Q = pd.DataFrame({k: nxt.where(q == k).mean(1) for k in range(5)}).dropna()
    Q = Q.loc['2017':]
    ew = nxt.where(sig.notna()).mean(1).reindex(Q.index)
    Q.index = Q.index.to_timestamp()
    ew.index = Q.index
    print(f"{lab}: n months {len(Q)}  quintiles " + ' '.join(f"{Q[k].mean() * 100:+.2f}" for k in range(5)))
    for bl, x in (('Q1-Q5', Q[0] - Q[4]), ('Q1-EW', Q[0] - ew), ('Q5-EW', Q[4] - ew)):
        print(f"  {bl}  " + ' | '.join(f"{s.mean() * 100:+.2f}% t {s.mean() / s.std() * len(s) ** .5:+.1f}" for s in (x, x[:'2021'], x['2022':])))
