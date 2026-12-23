"""SPX 0DTE "these calls doubled almost every time" (video uTqk4MPDiz8), 2026-12-23. Signal: a 15-minute bar that dips >= 0.1%
below its open and closes >= 1% above its low; he then counts how often the next 3 bars (45 min) reach +0.3% / +1% (best
price, MFE) and calls that a doubled / 5x 0DTE call. 24 hits on SPX. Here: SPY / QQQ / IWM 1m RTH 2020-2026 -> 15m bars;
for each hit the 45-minute MFE (max high / close - 1), MAE, and the close-to-close return at +45m; control = every other bar
with a >= 1% range (same volatility, no shape), and all bars. IS 2020-23, OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/magic15.py"""
import pandas as pd
from engine.experiments.vwap_fade import bars1

out = [__doc__.split('\n')[0]]
for tk in ('SPY', 'QQQ', 'IWM'):
    b = bars1(tk)
    b = b.groupby(b.index.date, group_keys=False).apply(lambda d: d.resample('15min', origin='start_day', offset='9h30min').agg(
        {'open': 'first', 'high': 'max', 'low': 'min', 'close': 'last'}).dropna())
    day = pd.Series(b.index.date, b.index)
    fh = pd.concat([b.high.groupby(day.values).shift(-k) for k in (1, 2, 3)], axis=1)
    fl = pd.concat([b.low.groupby(day.values).shift(-k) for k in (1, 2, 3)], axis=1)
    f = pd.DataFrame({'mfe': fh.max(axis=1, skipna=False) / b.close - 1, 'mae': fl.min(axis=1, skipna=False) / b.close - 1,
                      'ret': b.close.groupby(day.values).shift(-3) / b.close - 1}).dropna()
    sig = (b.low / b.open - 1 <= -.001) & (b.close / b.low - 1 >= .01)
    ctl = ((b.high / b.low - 1) >= .01) & ~sig
    out.append(f"\n{tk}: {len(b)} 15m bars, {int(sig.sum())} signals ({sig[sig].index.year.value_counts().sort_index().to_dict()})")
    for lab, m in (('signal', sig), ('control >=1% range', ctl), ('all bars', pd.Series(True, b.index))):
        for per, sl in (('all', slice(None)), ('IS', slice(None, '2023')), ('OOS', slice('2024', None))):
            x = f[m.reindex(f.index, fill_value=False)].loc[sl]
            if len(x):
                out.append(f"  {lab:18s} {per:3s} n {len(x):5d}  MFE>=0.3% {(x.mfe >= .003).mean():.0%}  >=1% {(x.mfe >= .01).mean():.0%}  "
                           f"MAE<=-0.3% {(x.mae <= -.003).mean():.0%}  ret45 mean {x.ret.mean():+.3%} median {x.ret.median():+.3%} "
                           f"win {(x.ret > 0).mean():.0%}")
    x = f[sig.reindex(f.index, fill_value=False)]
    if len(x):
        out.append(f"  signal trades: " + ' '.join(f"{d:%Y-%m-%d %H:%M} {r:+.2%}" for d, r in x.ret.items()))
print('\n'.join(out))
open('engine/reports/magic15.txt', 'w').write('\n'.join(out) + '\n')
