"""Momentum crashes and their fixes on the top 500 stocks by dollar volume (pairs_ggr.py universe), monthly 2017-2026:
- plain 12-1 momentum: long the top decile, short the bottom decile of the t-12..t-1 month return, equal weight;
- Barroso & Santa-Clara 2015 (JFE "Momentum has its moments"): scale WML to 12% annual vol by its trailing 126-day
  daily realised vol;
- Daniel & Moskowitz 2016 (JFE "Momentum crashes"): bear state = SPY 24-month return < 0; WML is cut to 0 in bear
  states, and the dynamic version w = forecast mean / trailing variance, mean forecast lower when bear x high market vol.
Daily book, 10 bp per side on monthly turnover. Also long-only top decile vs equal weight.
CAGR / Sharpe / worst month [all | <=2021 | 2022+].
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/mom_crash.py"""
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
        b = b[b.index < f'{y + 1}-02-01']   # through Jan y+1: December picks that leave the top 500 still earn their January
        if len(b) < 260 or b.index[-1] < pd.Timestamp(f'{y}-01-31'):
            continue
        for k, s in (('c', b.adj_close),):
            cols.setdefault(k, {}).setdefault(tk, []).append(s)
        cols.setdefault('live', {}).setdefault(tk, []).append(pd.Series(True, b[f'{y}':f'{y}'].index))
P = {k: pd.DataFrame({tk: pd.concat(v).groupby(level=0).last() for tk, v in d.items()}).sort_index() for k, d in cols.items()}
c = P['c']['2015':]
live = P['live'].reindex(c.index).fillna(False).astype(bool)
r = c.pct_change(fill_method=None).shift(-1).fillna(0)   # r[t] = close t -> t+1, weights set at close t
ends = c.groupby(c.index.to_period('M')).tail(1).index
mom = (c.shift(21) / c.shift(252) - 1).where(live)
q = mom.loc[ends].rank(axis=1, pct=True)
win = (q > .9).astype(float)
los = (q <= .1).astype(float)
W = (win.div(win.sum(1), axis=0) - los.div(los.sum(1), axis=0)).reindex(c.index).ffill().fillna(0)
L = win.div(win.sum(1), axis=0).reindex(c.index).ffill().fillna(0)
E = live.astype(float).div(live.sum(1), axis=0)
cost = lambda w: w.diff().abs().sum(1) * COST
wml = (W * r).sum(1) - cost(W)
spy = data.bars('SPY', '2014-01-01').adj_close.reindex(c.index)
bear = (spy / spy.shift(504) - 1 < 0)
mvol = spy.pct_change().rolling(126).std() * 252 ** .5
rv = wml.rolling(126).std().shift() * 252 ** .5
sc = (.12 / rv).clip(upper=2).reindex(ends).reindex(c.index).ffill()   # set at month end, held for the month
bs = sc * wml
dm_on = (~bear).astype(float).reindex(ends).reindex(c.index).ffill()
mu = (wml.rolling(504).mean().shift() - 0.002 * (bear & (mvol > mvol.expanding(252).median()))).reindex(ends).reindex(c.index).ffill()
var = wml.rolling(126).var().shift().reindex(ends).reindex(c.index).ffill()
dyn = (mu / var).clip(-2 / .2 ** 2 / 252, None)
dyn = (dyn / dyn['2017':].abs().mean()).clip(-2, 2) * wml   # normalised to mean |w| 1


def show(x):
    x = x['2017':].iloc[:-1]
    def one(s):
        m = (1 + s).resample('ME').prod() - 1
        return f"CAGR {((1 + s).prod() ** (252 / len(s)) - 1) * 100:+6.1f}% Shp {s.mean() / s.std() * 252 ** .5:+.2f} worst {m.min() * 100:+5.1f}%"
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


print(f"[all | <=2021 | 2022+]  bear months 2017+: {bear.reindex(ends)['2017':].mean():.0%}")
for lab, x in (('WML plain', wml), ('WML vol-scaled (B-SC)', bs), ('WML off in bear (D-M)', dm_on * wml),
               ('WML dynamic (D-M)', dyn), ('winners long-only', (L * r).sum(1) - cost(L)), ('EW universe', (E * r).sum(1)),
               ('SPY', spy.pct_change().shift(-1))):
    print(f"  {lab:24s} {show(x)}")
