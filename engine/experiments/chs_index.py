"""Crash forecasting from detrended volume at the index level (Chen, Hong & Stein 2001, JFE "Forecasting crashes: trading
volume, past returns, and conditional skewness"; the market-level version is in their section V): high detrended
turnover and high past returns precede more negative skewness. SPY / QQQ daily bars 2016-12..2026 (dollar-share volume
split-adjusted). Detrended volume dt = log(126-day mean volume / prior 252-day mean, i.e. days 127-378 back); past return = 126-day return.
Targets over the next 21 sessions: NCSKEW (negative skewness of daily returns), worst drawdown, return < -5%.
Rows by trailing-only dt tercile (expanding cutoffs after a 250-day burn-in) [all | <=2021 | 2022+], plus a high-past-
return split. Non-overlapping 21-day blocks for the counts.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/chs_index.py"""
import numpy as np
import pandas as pd
from engine import data

for tk in ('SPY', 'QQQ'):
    b = data.bars(tk, '2015-01-01')
    c, v = b.adj_close, b.volume * b.close / b.adj_close
    r = np.log(c).diff()
    dt = np.log(v.rolling(126).mean() / v.shift(126).rolling(252).mean())
    past = c.pct_change(126)
    fr = pd.concat([r.shift(-k) for k in range(1, 22)], axis=1)
    n = 21
    ncs = -(n * (n - 1) ** 1.5 * (fr ** 3).sum(1)) / ((n - 1) * (n - 2) * ((fr ** 2).sum(1)) ** 1.5)
    worst = (c.rolling(21).min().shift(-21) / c - 1)
    f21 = c.shift(-21) / c - 1
    d = pd.DataFrame({'dt': dt, 'past': past, 'ncs': ncs, 'worst': worst, 'f21': f21}).dropna()
    lo, hi = d.dt.expanding(250).quantile(1 / 3), d.dt.expanding(250).quantile(2 / 3)
    d['g'] = np.where(d.dt < lo, 'low dt', np.where(d.dt >= hi, 'high dt', 'mid dt'))
    d = d[lo.notna()].iloc[::21]
    print(f"\n{tk} {d.index[0]:%Y-%m}..{d.index[-1]:%Y-%m}, {len(d)} blocks; corr(dt, next NCSKEW) "
          + ' | '.join(f"{z.dt.corr(z.ncs):+.2f}" for z in (d, d[:'2021'], d['2022':])))
    for lab, z in (('all', d), ('<=2021', d[:'2021']), ('2022+', d['2022':]), ('past 126d return > 10%', d[d.past > .1])):
        print(f"  {lab}")
        for g in ('low dt', 'mid dt', 'high dt'):
            x = z[z.g == g]
            if len(x):
                print(f"    {g:8s} n {len(x):3d} NCSKEW {x.ncs.mean():+.2f} worst {x.worst.mean() * 100:+5.1f}% "
                      f"P(21d < -5%) {(x.f21 < -.05).mean():4.0%} mean 21d {x.f21.mean() * 100:+.1f}%")
