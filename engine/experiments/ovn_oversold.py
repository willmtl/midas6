"""Overnight after oversold (video _XVib3RF9sU, Quantified Strategies "4 overnight trading strategies", SPY since 1993):
buy the close after 3 lower closes in a row (claim: 661 trades, +0.13% to the next open, +0.24% held to the next close)
or when RSI(2) < 10 (741 trades, +0.14%, 62% win; +0.27% to the close). Here per era and ticker: mean bp, t, win,
top-10% share, vs the unconditional night / close-to-close; no costs (add ~1 bp a round trip).
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ovn_oversold.py"""
import numpy as np
from engine import data

ERAS = (("93-13", "1993", "2013"), ("14-19", "2014", "2019"), ("20-23", "2020", "2023"), ("24+", "2024", "2026"))
out = [__doc__.splitlines()[0], ""]
for tk in ("SPY", "QQQ", "IWM"):
    b = data.bars(tk, "1993-01-01")
    c = b.adj_close
    ovn = (b.adj_open.shift(-1) / c - 1) * 1e4   # tonight, close -> next open
    cc = (c.shift(-1) / c - 1) * 1e4             # close -> next close
    d = c.diff()
    rs = d.clip(lower=0).ewm(alpha=1 / 2).mean() / (-d.clip(upper=0)).ewm(alpha=1 / 2).mean()
    rsi = 100 - 100 / (1 + rs)
    sig = {"3 down": (d < 0) & (d.shift() < 0) & (d.shift(2) < 0), "RSI2<10": rsi < 10}
    out.append(tk)
    for sn, s in sig.items():
        for hn, h in (("to open", ovn), ("to close", cc)):
            for name, a, z in ERAS:
                x, base = h[s][a:z].dropna(), h[a:z].dropna()
                top = x.nlargest(max(len(x) // 10, 1)).sum() / x.sum() if x.sum() > 0 else np.nan
                out.append(f"  {sn:8s} {hn:8s} {name:6s} n {len(x):4d} mean {x.mean():+6.1f} bp (all {base.mean():+5.1f}) "
                           f"t {x.mean() / x.std() * np.sqrt(len(x)):+5.2f} win {(x > 0).mean():4.0%} top10% {top:5.0%}")
    out.append("")
open("engine/reports/ovn_oversold.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
