"""Overnight returns, daytime reversals (Akbas, Boehmer, Jiang & Koch 2022, JFE): the "tug of war" between overnight and
daytime traders; stocks with an abnormally high frequency of positive overnight returns followed by negative daytime
reversals (NR) earn higher next-month returns, and NR minus the opposite pattern (PR) is the signal. Monthly frequencies from
daily open/close on the top 500 stocks by dollar volume (xs_cgo.py loader and quintile sort, Q5 = high NR - PR).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/xs_daytime_reversal.py"""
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
        for k, s in (('c', b.adj_close), ('o', b.open * b.adj_close / b.close)):
            cols.setdefault(k, {}).setdefault(tk, []).append(s)
        cols.setdefault('live', {}).setdefault(tk, []).append(pd.Series(True, b[f'{y}':f'{y}'].index))   # member in year y only
P = {k: pd.DataFrame({tk: pd.concat(v).groupby(level=0).last() for tk, v in d.items()}).sort_index() for k, d in cols.items()}
c = P['c']['2016':]
o = P['o'].reindex(c.index)
live = P['live'].reindex(c.index).fillna(False).astype(bool)
r = c.pct_change(fill_method=None)
mon = c.index.to_period('M')
on, day = o / c.shift() - 1, c / o - 1
nr = ((on > 0) & (day < 0)).astype(float).where(on.notna() & day.notna())
pr = ((on < 0) & (day > 0)).astype(float).where(on.notna() & day.notna())
SIGS = {'NR - PR frequency (Q5 = high)': (nr - pr).groupby(mon).mean(), 'NR frequency': nr.groupby(mon).mean(),
        'NR - PR 12m average': (nr - pr).groupby(mon).mean().rolling(12, min_periods=6).mean()}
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
