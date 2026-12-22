"""Three monthly cross-sectional sorts on the top 500 stocks by dollar volume (coskew.py / ivol_salience.py loader and
quintile sort, Q1 = low signal, mean next-month %, t [all | <=2021 | 2022+]):
- Echo / intermediate momentum (Novy-Marx 2012, JFE "Is momentum really momentum?"): the 12-7 month return predicts
  better than the recent 6-2; standard 12-2 as the control.
- Betting against correlation (Asness, Frazzini, Gormsen & Pedersen 2020, JFE): low correlation with the market earns
  more, beyond low beta; here the 1-year daily correlation with SPY.
- Long-term reversal (De Bondt & Thaler 1985, JF): 3-year losers (months 36-13) beat winners. The price history per
  ticker only reaches back to its first membership year (2016+), so this one starts around 2019 and has fewer names.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/xs_batch3.py"""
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
        for k, s in (('c', b.adj_close),):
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
rc = r.rolling(252, min_periods=200)
corr = rc.corr(spy).groupby(mon).last()   # 1-year correlation with SPY at month end
SIGS = {'Novy-Marx 12-7 momentum': lc.shift(7) - lc.shift(12), 'standard 12-2 momentum': lc.shift(1) - lc.shift(12),
        'recent 6-2 momentum': lc.shift(1) - lc.shift(6), 'correlation with SPY (BAC: Q1 low)': corr,
        '36-13 month return (De Bondt-Thaler: Q1 losers)': lc.shift(12) - lc.shift(36)}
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
