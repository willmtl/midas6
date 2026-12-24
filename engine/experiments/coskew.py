"""Conditional skewness / coskewness (Harvey & Siddique 2000, JF "Conditional skewness in asset pricing tests"): stocks
with negative coskewness with the market (they fall hardest in market tail moves) earn a premium. Standardised
coskewness = E[e_i e_m^2] / (sqrt(E[e_i^2]) E[e_m^2]), e_i = CAPM residual vs SPY, e_m = demeaned SPY, over the trailing
252 daily returns at each month-end (the paper uses 60 months; this data starts 2016). Top 500 stocks by dollar volume
(ivol_salience.py loader and quintile sort); Q1 = lowest (most negative) coskewness, expected to earn the most.
Mean next-month %, t [all | <=2021 | 2022+].
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/coskew.py"""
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
        b = b[b.index < f'{y + 1}-02-01']   # through next January: a December formation needs next month's return even if the name leaves the list
        if len(b) < 260 or b.index[-1] < pd.Timestamp(f'{y}-01-31'):
            continue
        for k, s in (('c', b.adj_close),):
            cols.setdefault(k, {}).setdefault(tk, []).append(s)
        cols.setdefault('live', {}).setdefault(tk, []).append(pd.Series(True, b[f'{y}':f'{y}'].index))
P = {k: pd.DataFrame({tk: pd.concat(v).groupby(level=0).last() for tk, v in d.items()}).sort_index() for k, d in cols.items()}
c = P['c']['2016':]
live = P['live'].reindex(c.index).fillna(False).astype(bool)
r = c.pct_change(fill_method=None)
spy = data.bars('SPY', '2016-01-01').adj_close.pct_change().reindex(c.index)
rm = r.where(live).mean(1)
mon = c.index.to_period('M')


ends = r.groupby(mon).apply(lambda g: g.index[-1])
cs = {}
for p, d in ends.items():
    i = r.index.get_loc(d)
    if i < 252:
        continue
    g, m = r.iloc[i - 251:i + 1], spy.iloc[i - 251:i + 1].values
    ok = g.notna().sum() >= 200
    g = g.loc[:, ok].fillna(0).values
    em = m - m.mean()
    b = em @ (g - g.mean(0)) / (em @ em)
    e = g - g.mean(0) - np.outer(em, b)
    cs[p] = pd.Series((e * (em ** 2)[:, None]).mean(0) / (np.sqrt((e ** 2).mean(0)) * (em ** 2).mean()), r.columns[ok])
cs = pd.DataFrame(cs).T
cs.index = pd.PeriodIndex(cs.index, freq='M')
nxt = ((1 + r).groupby(mon).prod(min_count=1) - 1).iloc[:-1]   # drop the partial last month; no prices in a month = NaN, not 0%
nxt = nxt.shift(-1).where(live.groupby(mon).last())   # alive at formation; a delisting month's return stays
alive = live.groupby(mon).last()
print("Q1 = low signal; mean next-month return %  [all | <=2021 | 2022+]")
for lab, sig in (('coskew 252d', cs),):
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
