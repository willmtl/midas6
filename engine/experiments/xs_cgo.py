"""Capital gains overhang (Grinblatt & Han 2005, JFE "Prospect theory, mental accounting, and momentum"): the disposition
effect makes stocks with large unrealized gains vs a turnover-weighted reference price under-react, so high-overhang
stocks earn more; in their tests it subsumes momentum. Top 500 stocks by dollar volume (xs_batch3.py loader and quintile
sort, Q1 = low signal, mean next-month %, t [all | <=2021 | 2022+]); 12-2 momentum and 52-week-high ratio as controls.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/xs_cgo.py"""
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


lc = np.log(c).resample('ME').last()
lc.index = lc.index.to_period('M')
v = P['v'].reindex(c.index)
V = (0.004 * v / v.rolling(250, min_periods=120).mean()).clip(upper=0.5).fillna(0).values   # shortcut: no share counts, assumes 100%/yr turnover per stock
RP, rp = np.full(c.shape, np.nan), c.values[0].copy()
for t in range(len(c)):   # Grinblatt-Han reference price: RP_t = (1 - V_t) RP_t-1 + V_t P_t
    p = c.values[t]
    rp = np.where(np.isnan(rp), p, (1 - V[t]) * rp + V[t] * p)
    RP[t] = rp
cgo = (1 - pd.DataFrame(RP, c.index, c.columns) / c).where(v.rolling(250, min_periods=200).count() >= 200)
SIGS = {'capital gains overhang (Q5 = gains)': cgo.groupby(mon).last(), '12-2 momentum (control)': lc.shift(1) - lc.shift(12),
        '52-week high ratio (control)': (c / c.rolling(250).max()).groupby(mon).last()}
nxt = ((1 + r).groupby(mon).prod() - 1).iloc[:-1]   # drop the partial last month (data ends mid-December)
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
