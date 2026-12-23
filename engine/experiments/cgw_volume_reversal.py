"""Trading volume and serial correlation (Campbell, Grossman & Wang 1993, QJE): index returns on high-volume days
reverse (liquidity traders demand immediacy, market makers are paid by the reversal), low-volume days do not.
r(t+h) = a + (b + c V(t)) r(t), V = log volume minus its trailing 250-day mean of log volume (the paper's detrend).
SPY / QQQ daily 2017-2026 (data.bars). Slope t of b and c [all | <=2021 | 2022+], next day and next 5 days.
Book: long the next day after a down day on high volume (V above its trailing median), else buy-and-hold vs that day in
cash; and the mirror (skip the day after an up day on high volume). 1 bp per unit traded.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/cgw_volume_reversal.py"""
import numpy as np
import pandas as pd
from engine import data

COST = 1e-4


def ols_t(X, y):
    X = np.column_stack([np.ones(len(y)), X])
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    e = y - X @ b
    return b[1:] / np.sqrt(np.diag(np.linalg.inv(X.T @ X)) * (e @ e) / (len(y) - X.shape[1]))[1:]


def show(x):
    def one(s):
        return (f"CAGR {((1 + s).prod() ** (252 / len(s)) - 1) * 100:+6.1f}% Shp {s.mean() / s.std() * 252 ** .5:+.2f} "
                f"DD {((1 + s).cumprod() / (1 + s).cumprod().cummax().clip(lower=1) - 1).min() * 100:6.1f}%")
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


for tk in ('SPY', 'QQQ'):
    b = data.bars(tk, '2014-06-01')   # warmup: V (250d) and its 250-obs expanding median valid before 2017
    r = b.adj_close.pct_change()
    lv = np.log(b.volume * b.close / b.adj_close)
    V = lv - lv.rolling(250).mean().shift()
    print(f"\n{tk}   t of (b: r, c: r x V)   [all | <=2021 | 2022+]")
    for h in (1, 5):
        y = b.adj_close.shift(-h) / b.adj_close - 1
        d = pd.DataFrame({'r': r, 'rv': r * V, 'y': y}).dropna()['2017':].iloc[::h]   # every h-th day: non-overlapping y
        print(f"  next {h}d: " + ' | '.join('b {:+.1f} c {:+.1f}'.format(*ols_t(s[['r', 'rv']].values, s.y.values))
                                           for s in (d, d[:'2021'], d['2022':])))
    hi = V > V.expanding(250).median()
    nxt = r.shift(-1)
    for lab, skip in (('skip day after up day on high volume', (r > 0) & hi), ('skip day after down day on high volume', (r < 0) & hi),
                      ('skip day after up day on low volume', (r > 0) & ~hi), ('skip day after down day on low volume', (r < 0) & ~hi)):
        pos = (~skip).astype(float)
        print(f"  {lab:40s} {show((pos * nxt - pos.diff().abs() * COST)['2017':].dropna())}  skipped-day mean {nxt[skip]['2017':].mean() * 1e4:+.1f}bp")
    print(f"  {'buy-and-hold':40s} {show(nxt['2017':].dropna())}")
