"""Pocket pivot (Kacher & Morales, "Trade Like an O'Neil Disciple" 2010) and Minervini VCP breakout (via kovainvest article).
Pocket pivot: up day with volume above every down day's volume of the prior 10 sessions, close above the 50-day SMA and
within 5% of the 10-day SMA. VCP breakout: trend template (close > 50 > 150 > 200 SMA, 200 SMA rising over 20 sessions,
within 25% of the 252-day high, at least 30% above the 252-day low), contraction (10-day range / 60-day range < 0.35),
then a close above the prior 20-day high on volume >= 1.5x the 50-day average. Top 500 by dollar volume (xs_cgo.py
loader), 2017+. First signal per stock per 20 sessions; excess next 5/20/60-session return vs the equal-weight live
universe; t from monthly means, Newey-West for the overlapping windows [all | 2017-21 | 2022+]; control = trend-template stocks on any day.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/xs_pocket_vcp.py"""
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


def nw(m, lag):   # t of the mean, Newey-West: monthly means of h-session forward returns overlap the next months
    e = m.values - m.mean(); n = len(e)
    s = e @ e + 2 * sum((1 - k / (lag + 1)) * (e[k:] @ e[:-k]) for k in range(1, min(lag, n - 1) + 1))
    return m.mean() * n / np.sqrt(s)


cols = {}
for y in range(2017, 2027):
    for tk in members(y):
        try:
            b = prices(tk, y - 1)
        except Exception:
            continue
        b = b[b.index < f'{y + 1}-04-15']   # + ~70 sessions: forward returns of names that leave the universe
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

v = P['v'].reindex(c.index)
sma = lambda n: c.rolling(n).mean()
s10, s50, s150, s200 = sma(10), sma(50), sma(150), sma(200)
hi, lo = c.rolling(252, min_periods=200).max(), c.rolling(252, min_periods=200).min()
down_v = v.where(r < 0)
pp = live & (r > 0) & (v > down_v.shift(1).rolling(10, min_periods=1).max()) & (c > s50) & ((c / s10 - 1).abs() < 0.05)
tt = live & (c > s50) & (s50 > s150) & (s150 > s200) & (s200 > s200.shift(20)) & (c / hi > 0.75) & (c / lo > 1.30)
rng = lambda n: c.rolling(n).max() / c.rolling(n).min() - 1
vcp = tt & (rng(10).shift(1) / rng(60).shift(1) < 0.35) & (c > c.rolling(20).max().shift(1)) & (v >= 1.5 * v.rolling(50).mean().shift(1))
S = {'trend template, any day (control)': tt, 'pocket pivot': pp, 'pocket pivot in trend template': pp & tt,
     'VCP breakout on volume': vcp, '20-day high breakout in trend template (no VCP, no volume)': tt & (c > c.rolling(20).max().shift(1))}
for h in (5, 20, 60):
    fwd = c.ffill().shift(-h) / c - 1   # delisted inside the window: out at the last close
    bm = (1 + rm).rolling(h).apply(np.prod, raw=True).shift(-h) - 1
    ex = fwd.sub(bm, axis=0)
    for lab, s in S.items():
        s = s.fillna(False)
        if 'control' not in lab:   # first signal per stock per 20 sessions
            s = s & ~s.shift(1, fill_value=False).rolling(20, min_periods=1).max().astype(bool)
        x = ex.where(s).stack().dropna()
        out = []
        for a, b in (('2017', '2026'), ('2017', '2021'), ('2022', '2026')):
            z = x.loc[a:b]
            mm = z.groupby(z.index.get_level_values(0).to_period('M')).mean()
            out.append(f"{z.mean() * 100:+.2f}% (win {(z > 0).mean():.0%}, t {nw(mm, int(np.ceil(h / 21))):+.1f}, n {len(z)})")
        print(f"next {h:2d}d excess  {lab:58s} " + ' | '.join(out), flush=True)
