"""Connors VIX stretch (video HH95xQCKf8A, RIP Backtest short): buy SPY's close when the VIX closes >= 10% above its 10-day SMA
and SPY > its 200-day SMA; sell on the bounce (close > yesterday's high). Claim 1994-2026: 265 trades, +126% summed after costs,
passed their random-dip gate at the edge; the 3-days-stretched variant failed; most trades overlap earlier dip rules.
Here SPY and QQQ, 2 bp a round trip, per era, plus overlap of in-market days with RSI(2) < 10 (same exit), as in mr_entries.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/vix_stretch.py"""
import numpy as np
import pandas as pd
from engine import data

ERAS = (("93-13", "1993", "2013"), ("14-19", "2014", "2019"), ("20-23", "2020", "2023"), ("24+", "2024", "2026"))


def rsi(c, n):
    d = c.diff()
    return 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / n).mean() / (-d.clip(upper=0)).ewm(alpha=1 / n).mean())


def run(entry, c, h):
    pos, held, trades, ent = 0, np.zeros(len(c), bool), [], 0.0
    for i in range(1, len(c)):
        if pos and c.iloc[i] > h.iloc[i - 1]:
            pos = 0
            trades.append((c.index[i], c.iloc[i] / ent - 1 - 2e-4))
        elif not pos and entry.iloc[i]:
            pos, ent = 1, c.iloc[i]
        held[i] = pos
    return pd.Series(held, c.index), pd.Series(dict(trades))


vix = data.fred("VIXCLS").dropna()
out = [__doc__.splitlines()[0], ""]
for tk in ("SPY", "QQQ"):
    b = data.bars(tk, "1993-01-01")
    c, h = b.adj_close, b.adj_high
    v = vix.reindex(c.index).ffill()
    st = v >= 1.1 * v.rolling(10).mean()
    up = c > c.rolling(200).mean()
    sig = {"RSI2<10": rsi(c, 2) < 10, "VIX stretch 1d": st & up,
           "VIX stretch 3d": st & st.shift() & st.shift(2) & up, "VIX stretch 1d & not RSI2<10": st & up & ~(rsi(c, 2) < 10)}
    r = c.pct_change()
    base = None
    out.append(tk)
    for sn, s in sig.items():
        held, t = run(s, c, h)
        base = held if base is None else base
        bk = (r * held.shift().fillna(0)).fillna(0)
        for name, a, z in ERAS:
            x, d, hd = t[a:z], bk[a:z], held[a:z]
            pf = x[x > 0].sum() / -x[x < 0].sum()
            out.append(f"  {sn:29s} {name:6s} n {len(x):3d} win {(x > 0).mean():4.0%} PF {pf:4.2f} mean {x.mean() * 100:+.2f}% "
                       f"in {hd.mean():4.0%} Sharpe {d.mean() / d.std() * np.sqrt(252):+.2f} overlap RSI2 {(hd & base[a:z]).sum() / max(hd.sum(), 1):4.0%}")
    out.append("")
open("engine/reports/vix_stretch.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
