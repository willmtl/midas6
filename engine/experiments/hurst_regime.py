"""Hurst exponent regime switch (Peters 1994 "Fractal Market Analysis"; Quantpedia / Mitra 2012 "Hurst exponent and
trading signals"): H > 0.5 = trending, follow momentum; H < 0.5 = mean-reverting, fade it. Rolling H over the last
W days by the aggregated-variance method (slope of log sd of k-day sums on log k, k = 1, 2, 4, 8, 16) / 1, + 0.5 scale.
Daily SPY / QQQ 2017-2026 (data.bars). Books, 1 bp per unit traded:
- momentum 20d (long if the 20-day return > 0, else cash), split by H tercile (trailing-only cutoffs);
- switch: trend-follow when H > its trailing median, else buy after a 5-day drop (long if 5-day return < 0).
CAGR / Sharpe [all | <=2021 | 2022+].
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/hurst_regime.py"""
import numpy as np
import pandas as pd
from engine import data

COST = 1e-4
K = np.array([1, 2, 4, 8, 16])


def hurst(r, w):
    lk = np.log(K)
    sd = pd.DataFrame({k: np.log(r.rolling(k).sum().iloc[::1].rolling(w).std()) for k in K})
    return ((sd.values - sd.values.mean(1, keepdims=True)) @ (lk - lk.mean())) / ((lk - lk.mean()) ** 2).sum()


def show(x):
    def one(s):
        return f"CAGR {((1 + s).prod() ** (252 / len(s)) - 1) * 100:+6.1f}% Shp {s.mean() / s.std() * 252 ** .5:+.2f}"
    return ' | '.join(one(s) for s in (x, x[:'2021'], x['2022':]))


for tk in ('SPY', 'QQQ'):
    c = data.bars(tk, '2014-06-01').adj_close   # warmup: H (W<=250) and its 250-obs expanding cutoffs valid before 2017
    r = np.log(c).diff()
    nxt = c.pct_change().shift(-1)   # position set at today's close earns tomorrow
    m20, m5 = c.pct_change(20), c.pct_change(5)
    print(f"\n{tk}   [all | <=2021 | 2022+]")
    print(f"  buy-and-hold              {show(nxt['2017':].dropna())}")
    for w in (60, 120, 250):
        h = pd.Series(hurst(r, w), c.index)
        print(f"  W {w}: H mean {h['2017':].mean():.2f} sd {h['2017':].std():.2f}")
        lo, hi = h.expanding(250).quantile(1 / 3), h.expanding(250).quantile(2 / 3)
        mom = (m20 > 0).astype(float)
        book = lambda pos: (pos * nxt - COST * pos.diff().abs())['2017':].dropna()
        print(f"    momentum 20d            {show(book(mom))}")
        for lab, m in (('H low tercile', h < lo), ('H mid', (h >= lo) & (h < hi)), ('H high tercile', h >= hi)):
            print(f"    momentum 20d, {lab:10s}{show(book(mom.where(m, 0)))}  in {(mom.where(m, 0)['2017':]).mean():.0%}")
        sw = np.where(h > h.expanding(250).median(), mom, (m5 < 0).astype(float))
        print(f"    switch trend/revert     {show(book(pd.Series(sw, c.index)))}")
