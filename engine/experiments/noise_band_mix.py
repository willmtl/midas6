"""Noise-band intraday momentum (noise_band.py, 1x and vol-targeted) as an outside stream on the full mix (stack_gex_all.py's
mix()); QQQ at 1 bp a side, and QQQ_2bp / QQQ_3bp when run with NB_COSTS=1 (pickles from noise_band.daily). Added at 0.1 / 0.2 / 0.3 / 0.5. Intraday, so no overnight margin charge. Correlations and the mix's tail days it lands on, 2026-12-23.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/_run_cached.py engine/experiments/noise_band_mix.py"""
import pandas as pd
MYDOC = __doc__  # stack_gex_all sets its own DOC from an exec'd docstring
s = open('engine/experiments/stack_gex_all.py').read()
exec(s[:s.index('out = [DOC')])
from engine import data
out = [MYDOC.split('\n')[0], f"full mix: all {fmt(M0[P])}  IS {fmt(M0[IS])}  OOS {fmt(M0[OOS])}   (CAGR/Sharpe/DD)"]
import os
for tk in (('QQQ_2bp', 'QQQ_3bp') if os.environ.get('NB_COSTS') else ('QQQ', 'SPY')):
    D = pd.read_pickle(f"engine/reports/noise_band_{tk}.pkl")
    D.index = pd.to_datetime(D.index)
    for col in ('r', 'rv'):
        r = D[col].reindex(sess).fillna(0)
        on = (r != 0) & P
        out.append(f"{tk} noise band {col}: traded {on[P].mean():.0%} of mix days, corr with mix {r[P].corr(M0[P]):+.2f}, with core "
                   f"{r[P].corr(sr[P]):+.2f}; on the mix's bottom 1% days mean {r[M0 <= M0[P].quantile(.01)].mean() * 1e4:+.0f}bp, "
                   f"top 1% {r[M0 >= M0[P].quantile(.99)].mean() * 1e4:+.0f}bp")
        for w in (.1, .2, .3, .5):
            m = mix(extra=w * r)
            out.append(f"  + {w:.1f}: all {fmt(m[P])}  IS {fmt(m[IS])}  OOS {fmt(m[OOS])}")
print('\n'.join(out))
open('engine/reports/noise_band.txt', 'a').write('\n' + '\n'.join(out) + '\n')
