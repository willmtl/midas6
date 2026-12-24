"""Three Connors ETF rules not yet in the log (video gX8FjjKR7ec, "6 Larry Connors strategies", from High Probability ETF Trading;
the other three, RSI2 / R3 / TPS-like, were tested before). All need close > SMA200; buy the close; own exits; 2 bp a round trip.
  Double Seven: close at a 7-day low; sell at a 7-day high close.
  %b: Bollinger %b (5-day, 1 sd) < 0.2 three days running; sell when %b > 0.8.
  Cumulative RSI: RSI(2) summed over 2 days < 35; sell when RSI(2) > 65.
SPY and QQQ from 1993, per era, with overlap of in-market days with RSI(2) < 10 (the wheel's dip, mr_entries).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/connors3.py"""
import numpy as np
import pandas as pd
from engine import data

ERAS = (("93-13", "1993", "2013"), ("14-19", "2014", "2019"), ("20-23", "2020", "2023"), ("24+", "2024", "2026"))


def rsi(c, n):
    d = c.diff()
    return 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / n).mean() / (-d.clip(upper=0)).ewm(alpha=1 / n).mean())


def run(entry, exit_, c):
    pos, held, trades, ent = 0, np.zeros(len(c), bool), [], 0.0
    for i in range(1, len(c)):
        if pos and exit_.iloc[i]:
            pos = 0
            trades.append((c.index[i], c.iloc[i] / ent - 1 - 2e-4))
        elif not pos and entry.iloc[i]:
            pos, ent = 1, c.iloc[i]
        held[i] = pos
    return pd.Series(held, c.index), pd.Series(dict(trades))


out = [__doc__.splitlines()[0], ""]
for tk in ("SPY", "QQQ"):
    c = data.bars(tk, "1993-01-01").adj_close
    up = c > c.rolling(200).mean()
    r2 = rsi(c, 2)
    m, s = c.rolling(5).mean(), c.rolling(5).std()
    pb = (c - (m - s)) / (2 * s)
    base = run(up & (r2 < 10), c > c.shift(), c)[0]  # RSI2<10 with Connors' close > prior close exit, for the overlap only
    out.append(tk)
    for sn, e, x in (("Double Seven", up & (c <= c.rolling(7).min()), c >= c.rolling(7).max()),
                     ("%b < 0.2 x3", up & (pb < 0.2) & (pb.shift() < 0.2) & (pb.shift(2) < 0.2), pb > 0.8),
                     ("Cumulative RSI2 < 35", up & (r2 + r2.shift() < 35), r2 > 65)):
        held, t = run(e, x, c)
        bk = (c.pct_change() * held.shift(fill_value=False)).fillna(0)
        for name, a, z in ERAS:
            y, d, hd = t[a:z], bk[a:z], held[a:z]
            out.append(f"  {sn:21s} {name:6s} n {len(y):3d} win {(y > 0).mean():4.0%} PF {y[y > 0].sum() / -y[y < 0].sum():4.2f} "
                       f"mean {y.mean() * 100:+.2f}% PF-ex-top5 {(lambda v: v[v > 0].sum() / -v[v < 0].sum())(y.sort_values()[:-5]):4.2f} "
                       f"in {hd.mean():4.0%} Sharpe {d.mean() / d.std() * np.sqrt(252):+.2f} overlap RSI2 {(hd & base[a:z]).sum() / max(hd.sum(), 1):4.0%} entries RSI2<10 {(r2[a:z][(hd & ~hd.shift(fill_value=False))] < 10).mean():4.0%}")
    out.append("")
open("engine/reports/connors3.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
