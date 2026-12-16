"""A tale of night and day (Hendershott, Livdan & Rosch 2020, JFE): CAPM beta is priced overnight (close to open, high
beta earns more) and reversed intraday (open to close, high beta earns less). Top 500 universe as in volume_batch.py
(same loader, copied: importing it runs the whole batch). Beta = 252-day slope on the equal-weight universe
(close to close), known at the prior close. Daily mean overnight and intraday return by beta decile, Fama-MacBeth slope
t, [all | <=2021 | 2022+]. Volume twist: days split by SPY's first-day volume vs its 20-day mean (prior day for overnight).
Book: high-beta decile minus low-beta decile overnight only, gross, and the cost per side it can bear.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/night_day_beta.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.auditor_scan import prices

TOP = 500


def members(year):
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
        for k, s in (('c', b.adj_close), ('o', b.adj_open)):
            cols.setdefault(k, {}).setdefault(tk, []).append(s)
        cols.setdefault('live', {}).setdefault(tk, []).append(pd.Series(True, b[f'{y}':].index))
P = {k: pd.DataFrame({tk: pd.concat(v).groupby(level=0).last() for tk, v in d.items()}).sort_index() for k, d in cols.items()}
c, o = P['c']['2016':], P['o'].reindex(P['c']['2016':].index)
live = P['live'].reindex(c.index).fillna(False).astype(bool)
rcc = c.pct_change(fill_method=None)
ron = (o / c.shift() - 1).where(live)
rid = (c / o - 1).where(live)
mkt = rcc.where(live).mean(axis=1)
beta = (rcc.mul(mkt, axis=0).rolling(252, min_periods=200).mean() - rcc.rolling(252, min_periods=200).mean().mul(mkt.rolling(252).mean(), axis=0)) \
    .div(mkt.rolling(252).var(ddof=0), axis=0).shift().where(live)
ok = beta.notna() & ron.notna() & rid.notna()
dec = beta.where(ok).rank(axis=1, pct=True)
spy = data.bars('SPY', '2016-01-01').volume.reindex(c.index)
vhi = spy > spy.rolling(20).mean().shift()


def fm(ret):   # daily cross-section slope of return on beta
    x, y = beta.where(ok), ret.where(ok)
    xm, ym = x.sub(x.mean(axis=1), axis=0), y.sub(y.mean(axis=1), axis=0)
    return ((xm * ym).sum(axis=1) / (xm ** 2).sum(axis=1)).dropna()


def tt(s):
    return f"{s.mean() * 1e4:+6.2f}bp t {s.mean() / s.std() * len(s) ** .5:+4.1f}"


print(f"loaded {c.shape[1]} tickers; days with betas {int((ok.sum(axis=1) > 100).sum())}")
for lab, ret in (('overnight', ron), ('intraday', rid)):
    s = fm(ret)['2018':]
    print(f"\n{lab}: FM slope per unit beta  all {tt(s)} | <=2021 {tt(s[:'2021'])} | 2022+ {tt(s['2022':])}")
    vv = vhi.shift() if lab == 'overnight' else vhi   # overnight: the volume known at the prior close
    vv = vv.reindex(s.index).fillna(False).astype(bool)
    print(f"   high SPY volume {tt(s[vv])} | low {tt(s[~vv])}")
    q = [ret.where(ok & (dec > a) & (dec <= a + .1)).mean(axis=1)['2018':] for a in np.arange(0, 1, .1)]
    print("   decile mean bp/day low..high beta: " + ' '.join(f"{x.mean() * 1e4:+.1f}" for x in q))
    hl = (q[-1] - q[0]).dropna()
    yrs = len(hl) / 252
    print(f"   high-low beta {lab}: {tt(hl)}, {hl.sum() / yrs * 100:+.1f}%/yr gross; "
          f"break-even cost per side {hl.mean() / 4 * 1e4:+.2f}bp (4 sides a day); Shp gross {hl.mean() / hl.std() * 252 ** .5:+.2f}")
