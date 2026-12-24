"""Overnight price jumps (Bahcivan, Dam & Gonenc 2025, SSRN 5648748 "Dark side of the day"): cumulative overnight jump returns
over the past month negatively predict next-month returns (overreaction to overnight news; extreme deciles ~0.6%/month).
Jump = overnight (close to open) return beyond 3 standard deviations of the stock's trailing 60-day overnight returns; signal
= sum of the month's jump returns; total overnight return of the month as the control. Top 500 stocks by dollar volume
(xs_daytime_reversal.py loader with opens, xs_cgo.py quintile sort, Q5 = big positive jumps).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/xs_overnight_jumps.py"""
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
sd = on.rolling(60, min_periods=40).std().shift()
jmp = on.where(on.abs() > 3 * sd, 0).where(sd.notna())
SIGS = {'overnight jump sum, jumpers only (Q5 = up jumps)': jmp.groupby(mon).sum(min_count=1).replace(0, np.nan),  # zeros tie and empty the middle quintiles
        'overnight return sum (control)': on.groupby(mon).sum(min_count=1)}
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
