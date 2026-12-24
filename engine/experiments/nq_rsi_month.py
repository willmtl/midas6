"""Peak Algo "strategy of the month July 2026" Nasdaq RSI mean reversion (video jsbHljeHh4w), 2026-12-23. Claim: NQ daily
2010-2026, PF 5.18 (long 6.04, short 2.66), 15/16 years green. Rules said aloud (lengths/levels only on screen, so a grid):
long when close > SMA250 and RSI(n) < lo, exit when RSI > ex_l; short when close < SMA250 and RSI(n) > 100-lo, exit when
RSI < 100-ex_l; no long entries in February, no short entries in April. Lag 1 = filled at the signal close (as stated),
lag 2 = at the next close; 1 bp a side. QQQ (adjusted) 2000-2026 as the NQ proxy; IS 2010-23, OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/nq_rsi_month.py"""
import numpy as np
import pandas as pd
from engine import data


def rsi(c, n):
    d = c.diff()
    up, dn = d.clip(lower=0).ewm(alpha=1 / n).mean(), (-d).clip(lower=0).ewm(alpha=1 / n).mean()
    return 100 - 100 / (1 + up / dn)


def run(c, n, lo, ex, months=True, lag=1):   # pos decided at close t earns from close t+lag-1
    r, s, m = rsi(c, n), c.rolling(250).mean(), c.index.month
    pos, p, cur = np.zeros(len(c)), 0, None
    for t in range(250, len(c)):
        if p == 1 and r.iloc[t] > ex or p == -1 and r.iloc[t] < 100 - ex:
            p = 0
        if p == 0:
            if c.iloc[t] > s.iloc[t] and r.iloc[t] < lo and not (months and m[t] == 2):
                p = 1
            elif c.iloc[t] < s.iloc[t] and r.iloc[t] > 100 - lo and not (months and m[t] == 4):
                p = -1
        pos[t] = p
    pos = pd.Series(pos, c.index).shift(lag).fillna(0)
    ret = c.pct_change().fillna(0)
    return pos * ret - pos.diff().abs().fillna(0) * 1e-4, pos


def trades(d, pos):
    g = (pos != pos.shift()).cumsum()
    t = pd.DataFrame({'r': d, 'p': pos, 'g': g})[pos != 0].groupby('g').agg(r=('r', 'sum'), p=('p', 'first'))
    return t


def st(x):
    sh = x.mean() / x.std() * 252 ** .5 if x.std() else 0
    eq = (1 + x).cumprod()
    return f"Sh {sh:+.2f} CAGR {eq.iloc[-1] ** (252 / len(x)) - 1:+.1%} DD {(eq / eq.cummax() - 1).min():+.1%}"


c = data.bars('QQQ', '1999-01-01').adj_close
c = c[c.index >= '2009-01-01']
P, IS, OOS = slice('2010', None), slice('2010', '2023'), slice('2024', None)
out = [__doc__.split('\n')[0], f"QQQ B&H: all {st(c.pct_change().fillna(0)[P])}  IS {st(c.pct_change().fillna(0)[IS])}  OOS {st(c.pct_change().fillna(0)[OOS])}",
       "n lo ex months lag | trades long/short | PF long / short | win | all | IS | OOS | top5% trades share | long-only Sh / short-only sum"]
rows = []
for n in (2, 3, 5, 14):
    for lo, ex in ({2: ((10, 70), (5, 60), (15, 70)), 3: ((15, 70), (10, 60)), 5: ((25, 60), (20, 55)),
                    14: ((35, 55), (30, 50))}[n]):
        for months in (True, False):
            for lag in (1, 2):
                d, pos = run(c, n, lo, ex, months, lag)
                d, pos = d[P], pos[P]
                T = trades(d, pos)
                L, S = T[T.p > 0].r, T[T.p < 0].r
                pf = lambda x: x[x > 0].sum() / -x[x < 0].sum() if (x < 0).any() else np.inf
                top = T.r.nlargest(max(1, len(T) // 20)).sum() / T.r.sum() if T.r.sum() else np.nan
                dl = d.where(pos > 0, 0)
                out.append(f"{n:2d} {lo:2d} {ex:2d} {'Y' if months else 'N'} {lag} | {len(L)}/{len(S)} | {pf(L):.2f} / {pf(S):.2f} | "
                           f"{(T.r > 0).mean():.0%} | {st(d)} | {st(d[IS])} | {st(d[OOS])} | {top:.0%} | "
                           f"{dl.mean() / dl.std() * 252 ** .5:+.2f} / {S.sum():+.1%}")
print('\n'.join(out))
open('engine/reports/nq_rsi_month.txt', 'w').write('\n'.join(out) + '\n')
