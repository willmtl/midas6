"""First 15-minute candle red, second closes below its low: short to late day (video zqr_tq5_Pfc, Nifty, 27 trades Jan-Aug 2026,
win 63%, mean +0.07% a trade), 2026-12-23. On QQQ / SPY / IWM regular-session 15-minute bars 2020-2026: 9:30 bar red and the
9:45 bar closes below the 9:30 low -> short at the 9:45 bar's close (10:00). Stop: the first 15-minute close above the 9:30 high
(out at that close). Else out at the 14:45 bar's close (15:00, his 2:45 in a 3:30 session) or the 15:45 bar's close (16:00).
Mirror 'long': 9:30 green, 9:45 closes above its high, long. 1 bp a side, 1x notional (no compounding of the % column).
Columns: all | IS 2020-23 | OOS 2024+; tails = share of total from the top 5% of trades.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/red15.py"""
import numpy as np
import pandas as pd
from engine.experiments.vwap_fade import bars1

COST = 1e-4


def trades(df, d, out_bar):
    T = []
    for day, g in df.groupby(df.index.date):
        if len(g) < 26 or g.index[0].strftime('%H:%M') != '09:30':
            continue
        o, h, l, c = g.open.values, g.high.values, g.low.values, g.close.values
        if not (d * (c[0] - o[0]) > 0 and d * (c[1] - (h[0] if d == 1 else l[0])) > 0):
            continue
        stop = l[0] if d == 1 else h[0]
        x = c[out_bar]
        for j in range(2, out_bar + 1):
            if d * (c[j] - stop) < 0:
                x = c[j]
                break
        T.append((pd.Timestamp(day), d * (x / c[1] - 1) - 2 * COST))
    return pd.DataFrame(T, columns=['t', 'r'])


def st(T):
    if not len(T):
        return 'n    0'
    sh = T.r.mean() / T.r.std() * np.sqrt(len(T) / (len(T.t.dt.year.unique()) or 1)) if T.r.std() > 0 else 0
    return f"n {len(T):4d} win {(T.r > 0).mean():4.0%} mean {T.r.mean() * 100:+.3f}% t {T.r.mean() / T.r.std() * len(T) ** .5:+.2f} Sh/yr {sh:+.2f}"


if __name__ == '__main__':
    out = []
    for tk in ('QQQ', 'SPY', 'IWM'):
        b = bars1(tk)
        g = b.groupby(b.index.floor('15min'))
        df = pd.DataFrame({'open': g.open.first(), 'high': g.high.max(), 'low': g.low.min(), 'close': g.close.last()})
        for d, nm in ((-1, 'short (red)'), (1, 'long (green)')):
            for ob, lab in ((21, '15:00'), (25, '16:00')):
                T = trades(df, d, ob)
                s = T.r.sort_values(ascending=False); k = max(1, len(T) // 20)
                q = T.r.quantile([.05, .5, .95]) * 100
                out.append(f"\n{tk} {nm} out {lab}\n  all {st(T)}\n  IS  {st(T[T.t.dt.year <= 2023])}\n  OOS {st(T[T.t.dt.year >= 2024])}\n"
                           f"  2026 {st(T[T.t.dt.year == 2026])}\n  trade % q05/50/95 {q.iloc[0]:+.2f} {q.iloc[1]:+.2f} {q.iloc[2]:+.2f}; "
                           f"top 5% trades {s.iloc[:k].sum() / s.sum() if s.sum() > 0 else np.nan:.0%} of total")
    print('\n'.join(out))
    open('engine/reports/red15.txt', 'w').write(__doc__ + '\n'.join(out) + '\n')
