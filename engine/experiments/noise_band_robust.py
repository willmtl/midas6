"""Robustness of the noise-band rules (noise_band.py), 2026-12-23: lookback 10/14/20 and cost 1/2/3 bp a side on SPY/QQQ 1m 2020-2026,
and a pre-sample check on 2017-2019 from cached 5-minute bars (data.bars_5m; VWAP from bar close x volume).
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/noise_band_robust.py"""
import pandas as pd
from engine import data
from engine.experiments.noise_band import daily, st
from engine.experiments.vwap_fade import bars1

out = [__doc__.split('\n')[0]]
for tk in ('QQQ', 'SPY'):
    b = bars1(tk)
    out.append(f"\n{tk} 1m 2020-2026 (1x | IS20-23 | OOS24+):")
    for look in (10, 14, 20):
        for cost in (.0001, .0002, .0003):
            r = daily(tk, look, cost, b).r
            out.append(f"  look {look} cost {cost * 1e4:.0f}bp: {st(r)} | {st(r[:'2023'])} | {st(r['2024':])}")
    print('\n'.join(out[-10:]), flush=True)
    days = pd.bdate_range('2017-01-03', '2019-12-31')
    f = [data.bars_5m(tk, d.date()) for d in days]
    b5 = pd.concat([x for x in f if len(x)])
    pv = (b5.close * b5.volume).groupby(b5.index.date).cumsum()
    b5['vwap'] = pv / b5.volume.groupby(b5.index.date).cumsum()
    r = daily(tk, b=b5, sz=5)
    out.append(f"  5m 2017-2019 look 14 cost 1bp: {st(r.r)}; by year " + ' '.join(f"{y} {g.sum():+.1%}" for y, g in r.r.groupby(r.index.year)))
    print(out[-1], flush=True)
open('engine/reports/noise_band.txt', 'a').write('\n' + '\n'.join(out) + '\n')
