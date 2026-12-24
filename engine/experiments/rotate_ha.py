"""Earlier entry for the best rotation (rotate_dd 'daily HA only top 3 weekly'): hold the 3 of QQQ + 11 SPDR sectors with
the highest daily Heikin Ashi trend (weighted_ha > 0), unfilled slots in QQQ. Tests: (1) shorter HA lookback, (2) rebalance
weekday / every k days, (3) daily check with a buffer (keep a holding while it stays in the top K, swap in the best
non-held one), (4) trade at d+1's open instead of d+1's close. 5 bp per side, 2020-03 on, vs QQQ buy-hold.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/rotate_ha.py"""
import numpy as np
import pandas as pd
from engine import data, indicators as ind
from engine.experiments.wheel import stats
from engine.experiments.income_etfs import total_return

ETFS = ('QQQ', 'XLK', 'XLF', 'XLE', 'XLV', 'XLY', 'XLP', 'XLI', 'XLU', 'XLB', 'XLRE', 'XLC')
B = {k: data.bars(k, start='2016-12-01') for k in ETFS}
px = pd.DataFrame({k: B[k].adj_close for k in ETFS})
op = pd.DataFrame({k: B[k].adj_open for k in ETFS}).reindex(px.index)
ret = pd.DataFrame({k: total_return(k, "2016-12-01")[0] for k in px}).reindex(px.index).pct_change().fillna(0)   # with dividends (adj_close is split-only)
intra = (px / op - 1).fillna(0)   # open(d)->close(d)
gap = (1 + ret) / (1 + intra) - 1   # close(d-1)->open(d), incl. the dividend on its ex-date
adj = lambda b: [b[c] * b.adj_close / b.close for c in ('open', 'high', 'low', 'close')]   # split-adjusted OHLC
HA = {n: pd.DataFrame({k: ind.weighted_ha(*adj(B[k]), n=n) for k in ETFS}).reindex(px.index) for n in (3, 5, 7, 10, 15)}
row = lambda e: (lambda s: dict(cagr=s['cagr'] * 100, sharpe=s['sharpe'], max_dd=s['max_dd'] * 100,
                                c20_22=s['cagr 2020-22'] * 100, c23=s['cagr 2023+'] * 100))(stats(e))
eq = lambda r: pd.concat([pd.Series([1.0], [px.index[px.index < r.index[0]][-1]]), (1 + r).cumprod()])   # base 1.0 at the prior close


def target(h, days, n=3):
    """Top n by HA trend (> 0), 1/n each, rest QQQ; set on `days`, held between."""
    w = (h.where(h > 0).rank(axis=1, ascending=False) <= n).astype(float) / n
    w['QQQ'] += 1 - w.sum(axis=1)
    return w.where(days).ffill().fillna(0)


def buffered(h, K, n=3):
    """Daily: keep a holding while its HA is > 0 and it ranks in the top K; fill empty slots with the best non-held."""
    held, out = [], []
    for _, s in h.iterrows():
        top = s[s > 0].sort_values(ascending=False, kind='stable')
        held = [k for k in held if k in top.index[:K]]
        held += [k for k in top.index if k not in held][:n - len(held)]
        w = pd.Series(0.0, h.columns); w[held] = 1 / n; w['QQQ'] += 1 - w.sum()
        out.append(w)
    return pd.DataFrame(out, h.index)


def run(w, at_open=False):
    """w = target set at d's close; traded at d+1's close (default) or d+1's open."""
    cost = lambda x: x.diff().abs().sum(axis=1).fillna(0) * 0.0005
    if at_open:
        w1, w0 = w.shift(1).fillna(0), w.shift(2).fillna(0)       # held from d+1's open / before it
        r = (1 + (w0 * gap).sum(axis=1)) * (1 + (w1 * intra).sum(axis=1)) - 1 - cost(w1)
    else:
        w1 = w.shift(2).fillna(0)
        r = (w1 * ret).sum(axis=1) - cost(w1)
    r = r[r.index >= '2020-03-02']
    return row(eq(r)) | dict(trades_yr=w1.diff().abs().sum(axis=1)[r.index].gt(0).sum() / len(r) * 252)


dow = lambda d: pd.Series(px.index.dayofweek == d, px.index)
every = lambda k: pd.Series(np.arange(len(px)) % k == 0, px.index)
res = {}
for n in (3, 5, 7, 10, 15):
    res[f'HA{n} Fri'] = run(target(HA[n], dow(4)))
for d, name in enumerate(('Mon', 'Tue', 'Wed', 'Thu')):
    res[f'HA10 {name}'] = run(target(HA[10], dow(d)))
for k in (1, 2, 3):
    res[f'HA10 every {k}d'] = run(target(HA[10], every(k)))
for n in (5, 10):
    for K in (4, 5, 6):
        res[f'HA{n} daily, buffer top{K}'] = run(buffered(HA[n], K))
for n in (5, 10):
    res[f'HA{n} Fri, at open'] = run(target(HA[n], dow(4)), True)
    res[f'HA{n} buffer top5, at open'] = run(buffered(HA[n], 5), True)
for n in (5, 10):   # 5 sleeves, one per weekday: removes the rebalance-day luck
    res[f'HA{n} staggered Mon-Fri'] = run(sum(target(HA[n], dow(d)) for d in range(5)) / 5)
res['QQQ buy-hold'] = row(eq(ret.QQQ[ret.index >= '2020-03-02']))
print(pd.DataFrame(res).T.round(2).to_string())
