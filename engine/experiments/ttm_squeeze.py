"""TTM Squeeze on Nasdaq (video su8HzOOiPr0, "TTM Squeeze Trade Setup in Nasdaq (with 20 Year Backtest)"), 2026-12-23. The transcript
was blocked (HTTP 429), so this is John Carter's standard definition: squeeze on while Bollinger(20, 2) sits inside Keltner(20,
1.5 ATR); it "fires" on the first day it is off after >= k days on. Trade the fire at the close in the direction of momentum
(close - linear-regression midline of the 20-day (Donchian mid + SMA)/2 deviation, Carter's histogram, sign only); exit at the
close when the histogram falls for a long (rises for a short), or after 20 days. 1 bp a side. QQQ / SPY / IWM adjusted 2000-2026;
long-only and short-only shown; control = same-direction entries on random days with the same hold lengths. IS 2000-19 / 2020-23
/ OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/ttm_squeeze.py"""
import numpy as np
import pandas as pd
from engine import data


def squeeze(b, n=20):
    c, h, l = b.adj_close, b.adj_high, b.adj_low
    m, sd = c.rolling(n).mean(), c.rolling(n).std()
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    atr = tr.rolling(n).mean()
    on = (m + 2 * sd < m + 1.5 * atr) & (m - 2 * sd > m - 1.5 * atr)
    dev = c - ((h.rolling(n).max() + l.rolling(n).min()) / 2 + m) / 2
    x = np.arange(n)
    hist = dev.rolling(n).apply(lambda y: np.polyval(np.polyfit(x, y, 1), n - 1), raw=True)
    return on, hist


def trades(b, k):
    c = b.adj_close
    on, hist = squeeze(b)
    run = on.groupby((~on).cumsum()).cumsum()
    fire = ~on & (run.shift() >= k)
    out, t, i = [], 0, list(c.index)
    while t < len(c) - 1:
        if fire.iloc[t] and hist.iloc[t] == hist.iloc[t]:
            d = 1 if hist.iloc[t] > 0 else -1
            u = t + 1
            while u < len(c) - 1 and u - t < 20 and d * (hist.iloc[u] - hist.iloc[u - 1]) >= 0:
                u += 1
            out.append((i[t], i[u], d, d * (c.iloc[u] / c.iloc[t] - 1) - 2e-4))
            t = u
        t += 1
    return pd.DataFrame(out, columns=['a', 'b', 'd', 'r'])


def line(T, lab):
    if not len(T):
        return f"  {lab:24s} n 0"
    top = T.r.nlargest(max(1, len(T) // 20)).sum()
    return (f"  {lab:24s} n {len(T):3d} win {(T.r > 0).mean():.0%} mean {T.r.mean():+.2%} median {T.r.median():+.2%} "
            f"sum {T.r.sum():+.0%} t {T.r.mean() / T.r.std() * len(T) ** .5 if len(T) > 1 else 0:+.2f} top5% {top:+.0%} rest {T.r.sum() - top:+.0%}")


rng = np.random.default_rng(0)
out = [__doc__.split('\n')[0]]
for tk in ('QQQ', 'SPY', 'IWM'):
    b = data.bars(tk, '1999-01-01')
    c = b.adj_close
    for k in (1, 5):
        T = trades(b, k)
        T['hold'] = [c.index.get_loc(y) - c.index.get_loc(x) for x, y in zip(T.a, T.b)]
        out.append(f"\n{tk} squeeze >= {k}d on, fire")
        for per, m in (('all', T.a.notna()), ('2000-19', T.a.dt.year < 2020), ('2020-23', T.a.dt.year.between(2020, 2023)),
                       ('OOS 2024+', T.a.dt.year >= 2024)):
            out.append(line(T[m], per))
        out.append(line(T[T.d > 0], 'long only'))
        out.append(line(T[T.d < 0], 'short only'))
        ctl = []                                         # random entries, same direction and hold
        for _ in range(20):
            s = rng.integers(250, len(c) - 25, len(T))
            ctl += [d * (c.iloc[x + h] / c.iloc[x] - 1) - 2e-4 for x, d, h in zip(s, T.d, T.hold.clip(lower=1))]
        ctl = pd.Series(ctl)
        out.append(f"  control random days     n {len(ctl)} mean {ctl.mean():+.2%} median {ctl.median():+.2%} win {(ctl > 0).mean():.0%}")
print('\n'.join(out))
open('engine/reports/ttm_squeeze.txt', 'w').write('\n'.join(out) + '\n')
