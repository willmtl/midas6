"""Reddit "How to buy stocks near their lows" (2026): after a stock falls, don't buy early; enter on (1) 5 EMA crossing above
20 EMA, (2) basing at least 5% above the 52-week low, (3) the right side of the V (back above the level of 10 sessions
before the low), (4) a waterfall decline (bought late, after the first up day). Fundamentals (4M, DCF) and sentiment
(analyst cuts, capitulation posts) are not testable here. Top 500 by dollar volume (xs_cgo.py loader), stocks down >= 30%
from their 252-day high; first signal per stock per 60 sessions; excess next 20/60-session return vs the equal-weight
live universe, t from monthly means of events (clustering; Newey-West for the overlapping windows), vs buying the same fallen stocks on any day (control).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/xs_buy_lows.py"""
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

ema = lambda n: c.ewm(span=n, adjust=False).mean()
e5, e20 = ema(5), ema(20)
hi, lo = c.rolling(252, min_periods=200).max(), c.rolling(252, min_periods=200).min()
fallen = (c / hi < 0.70) & live
lo20 = c.rolling(20).min()
since_low = c.rolling(20).apply(lambda x: 19 - x.argmin(), raw=True)   # sessions since the 20-day low
S = {'any day (control)': fallen,
     '5 EMA crosses above 20 EMA': fallen & (e5 > e20) & (e5.shift(1) <= e20.shift(1)),
     'basing 5-15% above 52w low, no new low in 20d': fallen & (c / lo).ge(1.05) & (c / lo).le(1.15) & (lo == lo.shift(20)),
     'right side of V (back above level 10d before low)': fallen & since_low.ge(3) & since_low.le(15) & (c > c.shift(10).where(since_low == 0).ffill(limit=15)),
     'waterfall (-25% in 20d), first up day': fallen & (c / c.shift(20) < 0.75) & (r > 0) & (r.shift(1) <= 0)}
ew = rm
for h in (20, 60):
    fwd = c.ffill().shift(-h) / c - 1   # delisted inside the window: out at the last close
    bm = (1 + ew).rolling(h).apply(np.prod, raw=True).shift(-h) - 1
    ex = fwd.sub(bm, axis=0)
    for lab, s in S.items():
        s = s.fillna(False)
        if 'control' not in lab:   # first signal per stock per 60 sessions
            s = s & ~s.shift(1, fill_value=False).rolling(60, min_periods=1).max().astype(bool)
        x = ex.where(s).stack().dropna()
        out = []
        for a, b in (('2017', '2026'), ('2017', '2021'), ('2022', '2026')):
            z = x.loc[a:b]
            mm = z.groupby(z.index.get_level_values(0).to_period('M')).mean()
            out.append(f"{z.mean() * 100:+.2f}% (win {(z > 0).mean():.0%}, t {nw(mm, int(np.ceil(h / 21))):+.1f}, n {len(z)})")
        print(f"next {h}d excess  {lab:50s} " + ' | '.join(out), flush=True)
