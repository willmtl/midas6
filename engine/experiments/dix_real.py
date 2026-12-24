"""SqueezeMetrics DIX, the real series (video dGsAdXFUzIY, Option Omega: "DIX up = off-exchange buyers absorbing selling = SPY up
over the next days to months"). Earlier only a proxy was tested (RESEARCH_LOG "SqueezeMetrics DIX idea"). Data: the free
squeezemetrics.com/monitor/static/DIX.csv (2011-05+), saved as engine/.cache/squeeze/DIX_20261223.csv.
DIX is ranked against its own trailing 252 days (no look-ahead; the level drifts up over the years), quintiles 1 (low) .. 5 (high);
SPY forward 5 / 20-day return from the close (price only), mean and share up, per era. Then a book: hold SPY 20 days after a
top-quintile day, else cash, 2 bp a switch, vs buy and hold, with CAGR without the best 10 days.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/dix_real.py"""
import numpy as np
import pandas as pd
from engine import data

ERAS = (("all", "2012", "2026"), ("12-13", "2012", "2013"), ("14-19", "2014", "2019"), ("20-23", "2020", "2023"), ("24+", "2024", "2026"))
dix = pd.read_csv("engine/.cache/squeeze/DIX_20261223.csv", index_col="date", parse_dates=True).dix
c = data.bars("SPY", "2011-01-01").adj_close
d = dix.reindex(c.index).ffill()
q = pd.cut(d.rolling(252).rank(pct=True), [0, .2, .4, .6, .8, 1], labels=False) + 1
out = [__doc__.splitlines()[0], ""]
for h in (5, 20):
    f = c.shift(-h) / c - 1
    out.append(f"SPY forward {h}d by trailing DIX quintile: mean % (share up)")
    for name, a, z in ERAS:
        g = f[a:z].groupby(q[a:z])
        out.append(f"  {name:6s} " + "  ".join(f"Q{int(k)} {m * 100:+5.2f} ({u:3.0%})" for k, m, u in zip(g.mean().index, g.mean(), g.apply(lambda x: (x > 0).mean())))
                   + f"   all {f[a:z].mean() * 100:+5.2f}")
    out.append("")
r = c.pct_change()
pos = (q == 5).astype(float).rolling(20, min_periods=1).max().shift().fillna(0)
for sn, p in (("buy and hold", pd.Series(1.0, c.index)), ("20d after top-quintile DIX", pos), ("20d after bottom-quintile DIX", (q == 1).astype(float).rolling(20, min_periods=1).max().shift().fillna(0))):
    x0 = (r * p - p.diff().abs() * 2e-4).fillna(0)
    for name, a, z in ERAS:
        x = x0[a:z]
        eq = (1 + x).cumprod()
        out.append(f"  {sn:29s} {name:6s} CAGR {eq.iloc[-1] ** (252 / len(x)) - 1:+6.1%} Sharpe {x.mean() / x.std() * np.sqrt(252):+.2f} "
                   f"maxDD {(eq / eq.cummax() - 1).min():6.1%} in {p[a:z].mean():4.0%} CAGR-ex-best10 {(1 + x.drop(x.nlargest(10).index)).prod() ** (252 / len(x)) - 1:+6.1%}")
open("engine/reports/dix_real.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
