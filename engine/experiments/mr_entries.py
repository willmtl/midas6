"""Three SPY dip entries with the QS exit (close > yesterday's high), vs plain RSI(2) < 10, from videos
lF_D0WZNBgc (KAMA(5, 2, 30): buy the close below it, claim 8.5%/yr), 7RUVOGEtAe0 (slow stochastic 7/3 < 25, claim 394 trades,
77.7% win, PF 2.58) and 5yq3TpRpzuM (RSI(3) < 20 above the 200-day SMA, claim 253 trades, PF 2.60, 2015+ PF 2.18).
Enter and exit at the close, 2 bp a round trip. Per era: trades, win, PF, mean, time in market, book Sharpe (cash when out),
and the share of in-market days also held by the RSI(2) baseline.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/mr_entries.py"""
import numpy as np
import pandas as pd
from engine import data

ERAS = (("93-13", "1993", "2013"), ("14-19", "2014", "2019"), ("20-23", "2020", "2023"), ("24+", "2024", "2026"))


def kama(c, n=5, fast=2, slow=30):
    er = (c - c.shift(n)).abs() / c.diff().abs().rolling(n).sum()
    sc = ((er * (2 / (fast + 1) - 2 / (slow + 1)) + 2 / (slow + 1)) ** 2).values
    k, x = np.full(len(c), np.nan), c.values
    for i in range(n, len(c)):
        k[i] = x[i] if np.isnan(k[i - 1]) else k[i - 1] + sc[i] * (x[i] - k[i - 1])
    return pd.Series(k, c.index)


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
    held = pd.Series(held, c.index)
    return held, pd.Series(dict(trades)) if trades else pd.Series(dtype=float)


out = [__doc__.splitlines()[0], ""]
for tk in ("SPY", "QQQ"):
    b = data.bars(tk, "1993-01-01")
    c, h, lo = b.adj_close, b.adj_high, b.adj_low
    st = ((c - lo.rolling(7).min()) / (h.rolling(7).max() - lo.rolling(7).min()) * 100).rolling(3).mean()
    k = kama(c)
    sig = {"RSI2<10": rsi(c, 2) < 10, "KAMA5 cross below": (c < k) & (c.shift() >= k.shift()), "stoch7<25": st < 25,
           "RSI3<20 >SMA200": (rsi(c, 3) < 20) & (c > c.rolling(200).mean())}
    r = c.pct_change()
    base_held = None
    out.append(tk)
    for sn, s in sig.items():
        held, t = run(s, c, h)
        base_held = held if base_held is None else base_held
        bk = (r * held.shift().fillna(0)).fillna(0)
        for name, a, z in ERAS:
            x, d, hd = t[a:z], bk[a:z], held[a:z]
            pf = x[x > 0].sum() / -x[x < 0].sum()
            ov = (hd & base_held[a:z]).sum() / max(hd.sum(), 1)
            out.append(f"  {sn:16s} {name:6s} n {len(x):3d} win {(x > 0).mean():4.0%} PF {pf:4.2f} mean {x.mean() * 100:+.2f}% "
                       f"in {hd.mean():4.0%} Sharpe {d.mean() / d.std() * np.sqrt(252):+.2f} worst {x.min() * 100:+5.1f}% overlap RSI2 {ov:4.0%}")
    out.append("")
open("engine/reports/mr_entries.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
