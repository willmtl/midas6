"""How often does RSI(2) < 5 fire, and does a rarer version do better? Per stock: weak-spell sessions between signals.
Across 68 stocks: signals per day (a crowded day = market-wide selloff). Trades as late_entry.py (k=1: next open, +15% or
42 sessions). Stricter: RSI(2) < 1, 5d return <= -10%, and the day's signal count (alone vs crowded).
Run: deck-stack exec backend -- python rsi2_freq.py
"""
import numpy as np
import pandas as pd

exec(open("late_entry.py").read().split("rows = []")[0])
rows, cnt = [], np.zeros(len(ix))
for t in ST:
    d = px[t].reindex(ix)
    o, h, c = d.Open.values, d.High.values, d.Close.values
    dc = d.Close.diff()
    rsi = (100 - 100 / (1 + dc.clip(lower=0).ewm(alpha=.5).mean() / (-dc.clip(upper=0)).ewm(alpha=.5).mean())).values
    s = rsi < 5
    for i in np.flatnonzero(s & ~np.r_[False, s[:-1]] & weak):
        if 252 <= i < len(ix) - H - 1 and ix[i].year >= 1999 and not np.isnan(o[i + 1]):
            r, x = trade(o, h, c, i + 1)
            cnt[i] += 1
            rows.append((t, i, ix[i].year, rsi[i], c[i] / c[i - 5] - 1, r * 100, (r - (qc[x] / qo[i + 1] - 1)) * 100))
E = pd.DataFrame(rows, columns=["t", "i", "year", "rsi", "r5", "ret", "vsQQQ"])
E["crowd"] = cnt[E.i]
nw = (weak & (ix.year >= 1999)).sum()
print(f"weak sessions 1999+: {nw}; signals {len(E)}; per stock one every {nw * len(ST) / len(E):.0f} weak sessions; "
      f"days with >= 1 signal {(cnt > 0).sum()} ({(cnt > 0).sum() / nw:.0%} of weak sessions)")
f = {"n": ("ret", "size"), "mean": ("ret", "mean"), "median": ("ret", "median"), "win": ("ret", lambda x: (x > 0).mean() * 100),
     "vsQQQ": ("vsQQQ", "mean"), "vsQQQ 13+": ("vsQQQ", lambda x: x[E.loc[x.index, "year"] >= 2013].mean())}
for lab, g in [("all", E.assign(k="all").k), ("RSI(2)", pd.cut(E.rsi, [-1, 1, 2.5, 5])),
               ("5d return", pd.cut(E.r5, [-9, -.15, -.1, -.05, 9])), ("signals that day", pd.cut(E.crowd, [0, 1, 3, 9, 99]))]:
    print(f"\nby {lab}:")
    print(E.groupby(g, observed=True).agg(**f).round(1).to_string())
