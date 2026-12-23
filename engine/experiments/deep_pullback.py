"""QuantifiedStrategies "deep pullback" on SPY (video eV8YhMUpk3Q: 128 trades, win 78%, PF 3.0, CAGR 3% at 5% exposure,
max DD 14%), 2026-12-23. Buy at the close when: the close is the lowest close of the last 15 sessions, today's 1-day return is
the lowest of the last 10, and the close is above its 200-day SMA. Sell at the close when the close is above yesterday's high
("QS exit"). 1 bp a side, fully invested while in a trade. Also QQQ / IWM / DIA, and a looser 10-day-low version.
Columns: all 2000-2026 | 2000-19 | IS 2020-23 | OOS 2024+; tails = share of total P&L from the top 5% of trades.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/deep_pullback.py"""
import numpy as np
import pandas as pd
from engine import data

COST = 1e-4


def trades(b, lo_n=15, ret_n=10):
    c, h = b.adj_close, b.adj_high
    r = c.pct_change()
    sig = (c <= c.rolling(lo_n).min()) & (r <= r.rolling(ret_n).min()) & (c > c.rolling(200).mean())
    T, i, n = [], 0, len(c)
    while i < n:
        if sig.iloc[i]:
            j = i + 1
            while j < n and c.iloc[j] <= h.iloc[j - 1]:
                j += 1
            if j >= n:
                break
            T.append((c.index[i], c.index[j], c.iloc[j] / c.iloc[i] - 1 - 2 * COST))
            i = j
        i += 1
    return pd.DataFrame(T, columns=['a', 'b', 'r'])


def daily(b, T):
    c = b.adj_close
    eq = pd.Series(0.0, c.index)
    for a, x, _ in T.itertuples(index=False):
        m = (c.index > a) & (c.index <= x)
        eq[m] = c.pct_change()[m]
        eq[x] -= 2 * COST
    return eq


def st(eq, T):
    if eq.std() == 0 or not len(T):
        return 'n   0'
    cg = (1 + eq).prod() ** (252 / len(eq)) - 1
    dd = ((1 + eq).cumprod() / (1 + eq).cumprod().cummax() - 1).min()
    gp, gl = T.r[T.r > 0].sum(), -T.r[T.r < 0].sum()
    return (f"n {len(T):3d} win {(T.r > 0).mean():4.0%} PF {gp / gl if gl else np.inf:4.1f} mean {T.r.mean() * 100:+.2f}% "
            f"CAGR {cg * 100:+5.1f} Sh {eq.mean() / eq.std() * 252 ** .5:+.2f} DD {dd * 100:5.1f} exp {(eq != 0).mean():3.0%}")


if __name__ == '__main__':
    out = []
    for tk in ('SPY', 'QQQ', 'IWM', 'DIA'):
        b = data.bars(tk, '1999-01-01')
        b = b[b.index >= '1999-01-01']
        bh = b.adj_close.pct_change().fillna(0)[b.index >= '2000-01-01']
        for lo_n in (15, 10):
            T = trades(b, lo_n)
            T = T[T.a >= '2000-01-01']
            eq = daily(b, T)[b.index >= '2000-01-01']
            out.append(f"\n{tk} {lo_n}d low  (buy & hold Sh {bh.mean() / bh.std() * 252 ** .5:+.2f})")
            for nm, lo, hi in (('all  ', '2000', '2027'), ('00-19', '2000', '2020'), ('IS   ', '2020', '2024'), ('OOS  ', '2024', '2027')):
                m, mt = (eq.index >= lo) & (eq.index < hi), (T.a >= lo) & (T.a < hi)
                out.append(f"  {nm} {st(eq[m], T[mt])}")
            s = T.r.sort_values(ascending=False)
            k = max(1, len(T) // 20)
            q = T.r.quantile([.05, .5, .95]) * 100
            out.append(f"  trade % q05/50/95 {q.iloc[0]:+.2f} {q.iloc[1]:+.2f} {q.iloc[2]:+.2f}, worst {T.r.min() * 100:+.2f}; "
                       f"top 5% trades {s.iloc[:k].sum() / s.sum():.0%} of total; days in trade mean "
                       f"{np.mean([len(pd.bdate_range(a, x)) - 1 for a, x in zip(T.a, T.b)]):.1f}")
    print('\n'.join(out))
    open('engine/reports/deep_pullback.txt', 'w').write(__doc__ + '\n'.join(out) + '\n')
