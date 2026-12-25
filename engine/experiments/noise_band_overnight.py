"""Noise-band momentum: would holding the close position overnight (to the next open) make money? (user question 2026-12-25).
Position at the close = the paper rule's (hourly, 0.3 bp) open side at the bell; overnight = QQQ close -> next open, daily bars.
Split by long / short, IS 2020-23 / OOS 2024+, median and mean, and the overnight return of QQQ on all days for reference.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/noise_band_overnight.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.noise_band_perfect import frame, run
from engine.experiments.vwap_fade import bars1

F = frame(bars1('QQQ'))
log = []
pr = run(F, freq=60, cost=.3e-4, log=log)
days = pd.to_datetime(pr.index)
pos = pd.Series(0., pd.to_datetime(F['C'].index))
for i, k, s in log:
    if k == F['nb']:
        pos.iloc[i] = -s                                   # the close exit trades against the open side
pos = pos.reindex(days)
b = data.bars('QQQ')
b.index = pd.to_datetime(b.index).normalize()
on = (b.open.shift(-1) / b.close - 1).reindex(days)        # this close -> next open
t = pd.DataFrame({'pos': pos, 'on': on}).dropna()
t['pnl'] = t.pos * t.on - 2 * .3e-4 * (t.pos != 0)
out = [__doc__.split('\n')[0], '']
for nm, sl in (('all', slice(None)), ('IS 2020-23', slice(None, '2023')), ('OOS 2024+', slice('2024', None))):
    x = t[sl]
    out.append(f"{nm}: QQQ overnight all days mean {x.on.mean()*1e4:+.1f} bp median {x.on.median()*1e4:+.1f} (n {len(x)})")
    for side, v in (('long at close', 1), ('short at close', -1)):
        y = x[x.pos == v].pnl
        out.append(f"  {side:<15} n {len(y):4d} mean {y.mean()*1e4:+.1f} bp median {y.median()*1e4:+.1f} win {(y > 0).mean():.0%} sum {y.sum():+.1%}"
                   f" w/o top5 {y.drop(y.nlargest(5).index).sum():+.1%}")
print('\n'.join(out))
