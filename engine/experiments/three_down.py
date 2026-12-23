"""3 consecutive down closes -> buy at the close, exit at the close 5 trading days later (Quantified Strategies, audited in video
SCSrFjp2ks4 "SPY 3 down days, 33 years"), 2026-12-23. Variant: same with close > SMA200. 1 bp a side (deep_pullback.COST).
Daily adjusted bars 2000-2026; IS 2020-23 / OOS 2024+; tails. Reuses deep_pullback.daily / st.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/three_down.py"""
import numpy as np
import pandas as pd
from engine import data
from engine.experiments.deep_pullback import daily, st, COST


def trades(b, trend=False, k=3, hold=5):
    c = b.adj_close
    d = c.diff() < 0
    sig = d.rolling(k).sum() == k
    if trend:
        sig &= c > c.rolling(200).mean()
    T, i, n = [], 0, len(c)
    while i < n - hold:
        if sig.iloc[i]:
            T.append((c.index[i], c.index[i + hold], c.iloc[i + hold] / c.iloc[i] - 1 - 2 * COST))
            i += hold
        else:
            i += 1
    return pd.DataFrame(T, columns=['a', 'b', 'r'])


if __name__ == '__main__':
    out = [__doc__.split('\n')[0]]
    for tk in ('SPY', 'QQQ', 'IWM'):
        b = data.bars(tk, '1999-01-01')
        bh = b.adj_close.pct_change().fillna(0)[b.index >= '2000-01-01']
        out.append(f"\n{tk} (buy & hold Sh {bh.mean() / bh.std() * 252 ** .5:+.2f}; any 5-day hold mean "
                   f"{(b.adj_close.shift(-5) / b.adj_close - 1)[b.index >= '2000'].mean() * 100:+.2f}%)")
        for trend in (False, True):
            T = trades(b, trend)
            T = T[T.a >= '2000-01-01']
            eq = daily(b, T)[b.index >= '2000-01-01']
            out.append(f" {'SMA200 filter' if trend else 'plain'}")
            for nm, lo, hi in (('all  ', '2000', '2027'), ('00-19', '2000', '2020'), ('IS   ', '2020', '2024'), ('OOS  ', '2024', '2027')):
                m, mt = (eq.index >= lo) & (eq.index < hi), (T.a >= lo) & (T.a < hi)
                out.append(f"  {nm} {st(eq[m], T[mt])}")
            s = T.r.sort_values(ascending=False)
            k = max(1, len(T) // 20)
            q = T.r.quantile([.05, .5, .95]) * 100
            out.append(f"  trade % q05/50/95 {q.iloc[0]:+.2f} {q.iloc[1]:+.2f} {q.iloc[2]:+.2f}, worst {T.r.min() * 100:+.2f}; "
                       f"top 5% trades {s.iloc[:k].sum():+.1%} vs rest {s.iloc[k:].sum():+.1%}")
    print('\n'.join(out))
    open('engine/reports/three_down.txt', 'w').write('\n'.join(out) + '\n')
