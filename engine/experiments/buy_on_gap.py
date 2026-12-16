"""Buy-on-gap (Chan 2013, "Algorithmic Trading", ch. 4, example 4.1): at the open, buy the stocks whose open fell below
the previous day's low by more than 1 sd of their 90-day close-to-close returns, provided the open is still above the
20-day moving average of closes (a dip in an uptrend, not news-driven collapse); the 10 with the biggest gap, equal
weight, exit at the same day's close. Top 500 by dollar volume as the S&P 500 stand-in (pairs_ggr.py universe),
adjusted daily bars. Cost 5 bp per side. Daily mean and Sharpe of the book on days it trades, and the daily book
(cash when nothing qualifies) [all | <=2021 | 2022+]; also the no-MA-filter version and all qualifying stocks.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/buy_on_gap.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices

TOP, COST, N = 500, 5e-4, 10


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
        b = b[b.index < f'{y + 1}-01-01']
        if len(b) < 260 or b.index[-1] < pd.Timestamp(f'{y}-01-31'):
            continue
        for k, s in (('c', b.adj_close), ('o', b.adj_open), ('l', b.adj_low)):
            cols.setdefault(k, {}).setdefault(tk, []).append(s)
        cols.setdefault('live', {}).setdefault(tk, []).append(pd.Series(True, b[f'{y}':].index))
P = {k: pd.DataFrame({tk: pd.concat(v).groupby(level=0).last() for tk, v in d.items()}).sort_index() for k, d in cols.items()}
c, o, l = P['c']['2016':], P['o'].reindex(P['c']['2016':].index), P['l'].reindex(P['c']['2016':].index)
live = P['live'].reindex(c.index).fillna(False).astype(bool)
sd = c.pct_change(fill_method=None).rolling(90).std().shift()
gap = o / l.shift() - 1
ok = live & (gap < -sd)
ma = c.rolling(20).mean().shift()
intra = c / o - 1


def book(m, n=N):
    g = gap.where(m)
    pick = g.rank(axis=1) <= n
    r = intra.where(pick).mean(1) - 2 * COST
    return r['2017':].dropna(), pick['2017':].sum(1)


def show(x):
    def one(s):
        return f"{s.mean() * 1e4:+5.1f}bp t {s.mean() / s.std() * len(s) ** .5:+4.1f} Shp/day {s.mean() / s.std() * 252 ** .5:+.2f}"
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


def daily(x):
    x = x.reindex(c['2017':].index).fillna(0)
    return ' | '.join(f"CAGR {((1 + s).prod() ** (252 / len(s)) - 1) * 100:+6.1f}% Shp {s.mean() / s.std() * 252 ** .5:+.2f}"
                      for s in (x, x[:'2021'], x['2022':]))


print("[all | <=2021 | 2022+]")
for lab, m, n in (('Chan: gap < -1sd, open > MA20, 10 biggest', ok & (o > ma), N), ('no MA filter, 10 biggest', ok, N),
                  ('gap < -1sd, open > MA20, all', ok & (o > ma), 500)):
    r, k = book(m, n)
    print(f"  {lab:44s} days {len(r)} names/day {k[k > 0].mean():.1f}\n    per trade day {show(r)}\n    daily book    {daily(r)}")
print(f"  EW universe open->close (gross)              {show(intra.where(live).mean(1)['2017':].dropna())}")
