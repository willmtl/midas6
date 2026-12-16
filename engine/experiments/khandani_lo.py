"""Linear cross-sectional reversal (Lehmann 1990; Lo & MacKinlay 1990; Khandani & Lo 2007/2011 "What happened to the
quants in August 2007?"): each day hold w_i = -(r_i - r_mkt) / sum |r_j - r_mkt|, dollar neutral, 1x gross. Two
clocks: close-to-close (yesterday's return, hold to today's close) and Chan's open version (ch. 4: last close to
today's open return, hold open to close). Top 500 by dollar volume (pairs_ggr.py universe), adjusted daily bars.
Cost 5 bp per side of turnover (open version: the whole book is opened and closed each day). Also the volume
twist (Llorente et al. 2002 / Conrad, Hameed & Niden 1994): weights only on stocks below / above their own 20-day
median relative volume. CAGR / Sharpe [all | <=2021 | 2022+].
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/khandani_lo.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices

TOP, COST = 500, 5e-4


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
        for k, s in (('c', b.adj_close), ('o', b.adj_open), ('v', b.volume * b.close / b.adj_close)):
            cols.setdefault(k, {}).setdefault(tk, []).append(s)
        cols.setdefault('live', {}).setdefault(tk, []).append(pd.Series(True, b[f'{y}':].index))
P = {k: pd.DataFrame({tk: pd.concat(v).groupby(level=0).last() for tk, v in d.items()}).sort_index() for k, d in cols.items()}
c = P['c']['2016':]
o, v = P['o'].reindex(c.index), P['v'].reindex(c.index)
live = P['live'].reindex(c.index).fillna(False).astype(bool)
r = c.pct_change(fill_method=None).where(live)
gap = (o / c.shift() - 1).where(live)
intra = c / o - 1
vrel = v / v.rolling(20).median().shift()


def weights(x):
    d = x.sub(x.mean(1), axis=0)
    return -d.div(d.abs().sum(1), axis=0).fillna(0)


def show(x):
    x = x['2017':].dropna()
    def one(s):
        return f"CAGR {((1 + s).prod() ** (252 / len(s)) - 1) * 100:+6.1f}% Shp {s.mean() / s.std() * 252 ** .5:+.2f}"
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


print("[all | <=2021 | 2022+]")
for lab, m in (('all stocks', live), ('low relative volume', vrel < 1), ('high relative volume', vrel >= 1)):
    w = weights(r.where(m))
    cc = (w.shift() * r.fillna(0)).sum(1)
    print(f"  close-to-close, {lab:22s} gross {show(cc)}\n  {'':38s} net   {show(cc - w.diff().abs().sum(1).shift() * COST)}")
    w = weights(gap.where(m.shift(fill_value=False) & live))   # yesterday's volume: today's is unknown at the open
    oc = (w * intra.fillna(0)).sum(1)
    print(f"  open-to-close,  {lab:22s} gross {show(oc)}\n  {'':38s} net   {show(oc - 2 * COST * w.abs().sum(1))}")
