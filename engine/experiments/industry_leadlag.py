"""Intra-industry lead-lag (Hou 2007, RFS "Industry information diffusion and the lead-lag effect in stock returns"):
news reaches an industry's big, liquid firms first, so last week's big-firm industry return predicts the small firms'
return this week. Top 500 by dollar volume (pairs_ggr.py universe); industry labels from the all_fundamentals.json
snapshot (Yahoo-style industry, current names only: a survivorship caveat), industries with >= 4 live labelled
stocks. Each week (5 days): within an industry, "big" = top half by trailing 60-day dollar volume, "small" = the
rest. Signal = big firms' equal-weight 5-day return; long the small firms of the top-quintile industries, short
those of the bottom quintile, 5 bp per side. Control: the small firms' own industry return (plain industry momentum).
CAGR / Sharpe [all | <=2021 | 2022+], and the weekly slope t of small-firm next-week return on the big-firm signal.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/industry_leadlag.py"""
import json
from pathlib import Path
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
        b = b[b.index < f'{y + 1}-01-15']   # into next January: the last week's next return even if the name leaves the list
        if len(b) < 260 or b.index[-1] < pd.Timestamp(f'{y}-01-31'):
            continue
        for k, s in (('c', b.adj_close), ('v', b.close * b.volume)):
            cols.setdefault(k, {}).setdefault(tk, []).append(s)
        cols.setdefault('live', {}).setdefault(tk, []).append(pd.Series(True, b[f'{y}':f'{y}'].index))
P = {k: pd.DataFrame({tk: pd.concat(v).groupby(level=0).last() for tk, v in d.items()}).sort_index() for k, d in cols.items()}
c = P['c']['2016':]
dv = P['v'].reindex(c.index).rolling(60).mean()
ind = pd.Series({k: t.get('industry') for k, t in json.loads((Path(__file__).parents[1] / '.cache/all_fundamentals.json').read_text())['tickers'].items()})
ind = ind.reindex(c.columns)
live = P['live'].reindex(c.index).fillna(False).astype(bool) & ind.notna().values[None, :]
wk = c.index[252::5]
r5 = (c.ffill(limit=5) / c.shift(5) - 1).reindex(wk)   # a name delisted mid-week keeps its return to the last close
nx = r5.shift(-1)
L = live.reindex(wk)
big = dv.reindex(wk).where(L).T.groupby(ind).rank(pct=True).T > .5
n = L.T.groupby(ind).transform('sum').T
L &= n >= 4
sml = L & ~big
bsig = r5.where(L & big).T.groupby(ind).transform('mean').T.where(sml)
ssig = r5.where(sml).T.groupby(ind).transform('mean').T.where(sml)


def book(sig):
    g = sig.T.groupby(ind).first().T   # one value per industry
    q = g.rank(axis=1, pct=True)
    w = pd.DataFrame(0.0, wk, c.columns)
    for side, m in ((1, q > .8), (-1, q <= .2)):
        sel = sml & m.reindex(columns=ind.values).set_axis(c.columns, axis=1).fillna(False).astype(bool)
        w += side * sel.astype(float).div(sel.sum(1).replace(0, np.nan), axis=0).fillna(0)
    x = (w * nx.fillna(0)).sum(1) - w.diff().abs().sum(1) * COST
    return x.iloc[:-1]


def show(x):
    def one(s):
        return f"CAGR {((1 + s).prod() ** (52 / len(s)) - 1) * 100:+6.1f}% Shp {s.mean() / s.std() * 52 ** .5:+.2f}"
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


print(f"labelled tickers {ind.notna().sum()}, industries with >= 4 live (mean per week) {(n >= 4).T.groupby(ind).first().sum().mean():.0f}")
for lab, sig in (('big-firm lead (Hou)', bsig), ('small-firm own industry (control)', ssig), ('big minus small', bsig - ssig)):
    d = pd.DataFrame({'x': sig.stack(), 'y': nx.where(sml).stack()}).dropna()
    b = np.polyfit(d.x, d.y, 1)[0]
    t = d.groupby(level=0).apply(lambda g: np.polyfit(g.x, g.y, 1)[0] if len(g) > 10 else np.nan).dropna()   # Fama-MacBeth weekly slopes
    print(f"  {lab:34s} FM slope t {t.mean() / t.std() * len(t) ** .5:+.1f} | <=2021 {t[:'2021'].mean() / t[:'2021'].std() * len(t[:'2021']) ** .5:+.1f}"
          f" | 2022+ {t['2022':].mean() / t['2022':].std() * len(t['2022':]) ** .5:+.1f}\n    book {show(book(sig))}")
