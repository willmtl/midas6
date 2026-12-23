"""Initial balance breakout (RIP Backtest, ripbacktest.com/posts/initial-balance-breakout-strategy-nq/, frozen 21 Oct 2026:
NQ 2020-Sep 2026 PF 1.10-1.12 but 4/6 gates, ES fails on costs), 2026-12-23. IB = 9:30-10:29 high/low on 1m bars. From 10:30
a stop order at the IB high (long) and IB low (short); the first touched is the trade, no entry after 13:30, one a day.
X1: stop at the other IB side, target 1x IB extension. CLOSE: stop at the other side, no target. Exit at the 15:59 close.
Fill at the level or the bar's open if it gapped past; the stop is checked from the bar after entry; stop first when both are hit
in a bar; a bar touching both IB sides before entry skips the day. 1 bp a side. QQQ / SPY / IWM 1m RTH 2020-2026.
Periods as the post: dev 2020-23 / val 2024-Mar25 / holdout Apr25+.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/ib_break.py"""
import numpy as np
import pandas as pd
from engine.experiments.vwap_fade import bars1

COST = 1e-4


def trades(df):
    T = []
    for d, g in df.groupby(df.index.date):
        ib = g.between_time('09:30', '10:29')
        rest = g.between_time('10:30', '15:59')
        if len(ib) < 57 or len(rest) < 300:   # missing bars / early close
            continue
        hi, lo = ib.high.max(), ib.low.min()
        o, h, l, c = (rest[k].values for k in ('open', 'high', 'low', 'close'))
        t = rest.index
        i = side = None
        for k in range(len(rest)):
            if t[k].strftime('%H:%M') > '13:30':
                break
            up, dn = h[k] >= hi, l[k] <= lo
            if up and dn:
                break
            if up or dn:
                i, side = k, 1 if up else -1
                break
        if i is None:
            continue
        px = max(hi, o[i]) if side > 0 else min(lo, o[i])
        stop = lo if side > 0 else hi
        tgt = hi + (hi - lo) if side > 0 else lo - (hi - lo)
        for var in ('X1', 'CLOSE'):
            ex = c[-1]
            for k in range(i + 1, len(rest)):
                if (l[k] <= stop) if side > 0 else (h[k] >= stop):
                    ex = min(stop, o[k]) if side > 0 else max(stop, o[k])
                    break
                if var == 'X1' and ((h[k] >= tgt) if side > 0 else (l[k] <= tgt)):
                    ex = max(tgt, o[k]) if side > 0 else min(tgt, o[k])
                    break
            T.append((pd.Timestamp(d), var, side, side * (ex / px - 1), side * (ex - px) / abs(px - stop)))
    return pd.DataFrame(T, columns=['d', 'var', 'side', 'g', 'R'])


def st(T, cost=COST):
    if not len(T):
        return 'n 0'
    r = T.g - 2 * cost
    gp, gl = r[r > 0].sum(), -r[r < 0].sum()
    top = r.sort_values()[-max(1, len(r) // 20):].sum()
    return (f"n {len(r):4d} win {(r > 0).mean():4.0%} PF {gp / gl:4.2f} mean {r.mean() * 1e4:+6.1f} bp t {r.mean() / r.std() * len(r) ** .5:+5.2f} "
            f"grossR {T.R.mean():+.3f} Sh {r.mean() / r.std() * 252 ** .5:+.2f} "
            f"top5% {top / r.sum() * 100 if r.sum() > 0 else np.nan:5.0f}%")


if __name__ == '__main__':
    out = [__doc__.split('\n')[0]]
    for tk in ('QQQ', 'SPY', 'IWM'):
        A = trades(bars1(tk))
        for var in ('X1', 'CLOSE'):
            T = A[A['var'] == var]
            out.append(f"\n{tk} {var}")
            for nm, lo, hi in (('all    ', '2020', '2027'), ('dev20-23', '2020', '2024'), ('val24-Q1', '2024', '2025-04'),
                               ('hold25+ ', '2025-04', '2027')):
                out.append(f"  {nm} {st(T[(T.d >= lo) & (T.d < hi)])}")
            for c in (2e-4, 3e-4):
                out.append(f"  cost {c * 1e4:.0f}bp {st(T, c)}")
            out.append(f"  long  {st(T[T.side > 0])}")
            out.append(f"  short {st(T[T.side < 0])}")
            out.append('  by year bp/trade: ' + ' '.join(f"{y} {v * 1e4:+.1f}" for y, v in (T.g - 2 * COST).groupby(T.d.dt.year).mean().items()))
    open('engine/reports/ib_break.txt', 'w').write('\n'.join(out) + '\n')
    print('\n'.join(out))
