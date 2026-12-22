"""Liquidity and short-term reversal (Avramov, Chordia & Goyal 2006, JF "Liquidity and autocorrelations in individual
stock returns"): weekly reversal is concentrated in illiquid stocks, and selling pressure in illiquid stocks reverses
more. Top 500 by dollar volume (pairs_ggr.py universe), weekly (5-day) returns. Each week: Amihud illiquidity
(trailing 63-day mean |r| / dollar volume, rank within the week) and last week's return. Long the bottom decile of
last week's return (losers) within the most illiquid tercile vs within the most liquid tercile, vs the plain
loser decile and the equal-weight universe; 10 bp per side on the weekly turnover. Weekly mean, Sharpe
[all | <=2021 | 2022+].
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/acg_reversal.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices

TOP, COST = 500, 1e-3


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
        for k, s in (('c', b.adj_close), ('v', b.volume * b.close / b.adj_close)):
            cols.setdefault(k, {}).setdefault(tk, []).append(s)
        cols.setdefault('live', {}).setdefault(tk, []).append(pd.Series(True, b[f'{y}':].index))
P = {k: pd.DataFrame({tk: pd.concat(v).groupby(level=0).last() for tk, v in d.items()}).sort_index() for k, d in cols.items()}
c = P['c']['2016':]
live = P['live'].reindex(c.index).fillna(False).astype(bool)
r = c.pct_change(fill_method=None)
ill = (r.abs() / (c * P['v'].reindex(c.index))).rolling(63).mean()
W = c.index[c.index >= '2017-01-01'][::5]
cw = c.reindex(W)
past, nxt = cw.pct_change(fill_method=None).where(live.reindex(W)), (c.ffill(limit=5).reindex(W).shift(-1) / cw - 1)   # delisted mid-week: exit at the last close, not 0
ir = ill.reindex(W).where(past.notna()).rank(axis=1, pct=True)


def book(mask):
    w = mask.astype(float)
    w = w.div(w.sum(1), axis=0).fillna(0)
    return ((w * nxt.fillna(0)).sum(1) - w.diff().abs().sum(1) * COST).iloc[1:-1]


lr = past.rank(axis=1, pct=True)
pr = {k: past.where(m).rank(axis=1, pct=True) for k, m in (('illiq', ir > 2 / 3), ('liq', ir < 1 / 3))}


def show(x):
    def one(s):
        return f"{s.mean() * 100:+.2f}%/wk Shp {s.mean() / s.std() * 50.4 ** .5:+.2f}"   # 252 / 5 five-session blocks a year
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


print(f"weeks {len(W)}  [all | <=2021 | 2022+]")
print(f"  EW universe                   {show(nxt.where(past.notna()).mean(1).iloc[1:-1])}")
print(f"  losers decile                 {show(book(lr <= .1))}")
print(f"  losers decile, illiquid third {show(book(pr['illiq'] <= .1))}")
print(f"  losers decile, liquid third   {show(book(pr['liq'] <= .1))}")
print(f"  winners decile, illiquid third {show(book(pr['illiq'] > .9))}")
