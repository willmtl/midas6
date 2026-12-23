"""Raschke turtle soup (video wQY5BEw8yLs, RIP Backtest short): price makes a new 20-day low, then closes back above the old low
the same day; buy (mirror for shorts at highs). Claim on ES 2010-2026: 427 trades, ~0 after costs, the 10 best trades made all of it.
Here daily SPY/QQQ from 1993, buy the close on the reclaim, exit on the first close above the prior high (as mr_entries) or after
3 days; the short mirror too; 2 bp a round trip; overlap of in-market days with RSI(2) < 10, and PF without the 10 best trades.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/turtle_soup.py"""
import numpy as np
import pandas as pd
from engine import data

ERAS = (("93-13", "1993", "2013"), ("14-19", "2014", "2019"), ("20-23", "2020", "2023"), ("24+", "2024", "2026"))


def rsi(c, n):
    d = c.diff()
    return 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / n).mean() / (-d.clip(upper=0)).ewm(alpha=1 / n).mean())

out = [__doc__.splitlines()[0], ""]


def run(entry, exit_, c, side):
    pos, held, trades, ent = 0, np.zeros(len(c), bool), [], 0.0
    for i in range(1, len(c)):
        if pos and (exit_(i) or i - k >= 3):
            pos = 0
            trades.append((c.index[i], side * (c.iloc[i] / ent - 1) - 2e-4))
        elif not pos and entry.iloc[i]:
            pos, ent, k = 1, c.iloc[i], i
        held[i] = pos
    return pd.Series(held, c.index), pd.Series(dict(trades))


for tk in ("SPY", "QQQ"):
    b = data.bars(tk, "1993-01-01")
    c, h, lo = b.adj_close, b.adj_high, b.adj_low
    l20, h20 = lo.rolling(20).min().shift(), h.rolling(20).max().shift()
    r2 = rsi(c, 2) < 10
    out.append(tk)
    for sn, s, side, ex in (("long soup, exit > prior high", (lo < l20) & (c > l20), 1, lambda i: c.iloc[i] > h.iloc[i - 1]),
                            ("long soup, 3-day hold", (lo < l20) & (c > l20), 1, lambda i: False),
                            ("short soup, exit < prior low", (h > h20) & (c < h20), -1, lambda i: c.iloc[i] < lo.iloc[i - 1])):
        held, t = run(s, ex, c, side)
        for name, a, z in ERAS:
            x, hd = t[a:z], held[a:z]
            pf = lambda y: y[y > 0].sum() / -y[y < 0].sum()
            out.append(f"  {sn:29s} {name:6s} n {len(x):3d} win {(x > 0).mean():4.0%} PF {pf(x):4.2f} PF-ex-top10 {pf(x.sort_values()[:-10]):4.2f} "
                       f"mean {x.mean() * 100:+.2f}% in {hd.mean():4.0%} overlap RSI2 {(hd & r2[a:z]).sum() / max(hd.sum(), 1):4.0%}")
    out.append("")
open("engine/reports/turtle_soup.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
