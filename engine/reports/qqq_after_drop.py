"""Does a QQQ drop predict the next week? QQQ adjusted closes (bars start 2016-12): forward 5-session return and the odds of a > 3%
fall (about where a 0.20-delta 7-day put strike sits), after each market state at the close vs all days.
Windows overlap, so t uses n / 5 effective observations."""
import numpy as np, pandas as pd
from engine import data, indicators as ind

b = data.bars('QQQ', '2003-01-01'); a = b['adj'] if 'adj' in b else b['close']
r1, r5, r10 = (a.pct_change(n) for n in (1, 5, 10))
off, rsi = a / a.cummax() - 1, ind.rsi(a)
fwd = a.shift(-5) / a - 1
lo = a[::-1].rolling(5, min_periods=1).min()[::-1].shift(-1) / a - 1     # worst close in the next 5 sessions
C = {'all days': r1.notna(), 'day < -1%': r1 < -.01, 'day < -2%': r1 < -.02, 'day < -3%': r1 < -.03,
     '2 down days in a row': (r1 < 0) & (r1.shift() < 0), '5d < -3%': r5 < -.03, '5d < -5%': r5 < -.05, '10d < -5%': r10 < -.05,
     '10d < -10%': r10 < -.10, 'off ATH > 5%': off < -.05, 'off ATH > 10%': off < -.10, 'off ATH > 20%': off < -.20,
     'within 2% of ATH': off > -.02, 'below 200d SMA': a < a.rolling(200).mean(), 'below 50d SMA': a < a.rolling(50).mean(),
     'below 50d & day < -1%': (a < a.rolling(50).mean()) & (r1 < -.01), 'RSI < 30': rsi < 30, 'RSI > 70': rsi > 70}
for per, s in (('2016-12+', slice('2016', None)), ('2020+', slice('2020', None))):
    print(f'\n{per}: state at the close -> next 5 sessions (mean %, t, % of weeks down > 3% at the close / at any close)')
    base = fwd[s].dropna()
    for k, c in C.items():
        m = c[s].reindex(base.index).fillna(False).astype(bool); x = base[m]
        if len(x) < 20: continue
        t = (x.mean() - base[~m].mean()) / np.sqrt(x.var() / (len(x) / 5) + base[~m].var() / (max((~m).sum(), 1) / 5))
        print(f"{k:24s} n {len(x):5d} ({m.mean():4.0%})  mean {x.mean() * 100:+5.2f}  t vs rest {t:+5.1f}  "
              f"P(<-3%) {(x < -.03).mean() * 100:4.1f}  P(any<-3%) {(lo[s].reindex(x.index) < -.03).mean() * 100:4.1f}  "
              f"stdev {x.std() * 100:4.2f}", flush=True)
