"""Three calendar trades (video AX8g8iy1CJE, Quantified Strategies "5 seasonal trading strategies"; turn of month, Thanksgiving and pre-holiday are already logged):
Thanksgiving and pre-holiday are already in RESEARCH_LOG): close to close, no costs.
  Santa: buy the first Friday on/after Dec 15, sell the 3rd session of January (claim S&P +1.34% since 1960).
  Russell recon: buy the first session after June 23, sell the first session of July (claim R2000 +1.3% since 1987).
  Easter: buy the Wednesday close before Good Friday, sell Thursday's close (claim S&P +0.35%, 8x a random day).
Per trade, then per era: mean %, t, win, vs a random holding of the same length.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/seasonal3.py"""
import numpy as np
import pandas as pd
from engine import data

ERAS = (("93-13", 1993, 2013), ("14-19", 2014, 2019), ("20-23", 2020, 2023), ("24+", 2024, 2026))


def trades(ix):
    d = pd.Series(ix, ix)
    for y in sorted(set(ix.year)):
        s = d[(d.dt.year == y) & (d.dt.month == 12) & (d.dt.day >= 15) & (d.dt.weekday == 4)]
        e = d[(d.dt.year == y + 1) & (d.dt.month == 1)]
        if len(s) and len(e) >= 3:
            yield "Santa", s.iloc[0], e.iloc[2]
        s, e = d[(d.dt.year == y) & (d.dt.month == 6) & (d.dt.day > 23)], d[(d.dt.year == y) & (d.dt.month == 7)]
        if len(s) and len(e):
            yield "Russell recon", s.iloc[0], e.iloc[0]
        # Good Friday: the only Friday closure in Mar/Apr, so Thursday's next session is 4 days later
        th = d[(d.dt.year == y) & d.dt.month.isin([3, 4]) & (d.dt.weekday == 3) & (d.shift(-1) - d == pd.Timedelta(days=4))]
        if len(th) == 1 and ix.get_loc(th.iloc[0]) > 0:
            yield "Easter", ix[ix.get_loc(th.iloc[0]) - 1], th.iloc[0]


out = [__doc__.splitlines()[0], ""]
for tk in ("SPY", "QQQ", "IWM"):
    c = data.bars(tk, "1993-01-01").adj_close
    t = pd.DataFrame(list(trades(c.index)), columns=["k", "a", "z"])
    t["r"] = (c[t.z].values / c[t.a].values - 1) * 100
    t["n"] = [c.index.get_loc(z) - c.index.get_loc(a) for a, z in zip(t.a, t.z)]
    for k, g in t.groupby("k", sort=False):
        base = (c.pct_change(int(g.n.median())) * 100).mean()
        out.append(f"{tk} {k}: n {len(g)} hold {g.n.median():.0f}d mean {g.r.mean():+.2f}% (random {base:+.2f}%) "
                   f"t {g.r.mean() / g.r.std() * np.sqrt(len(g)):+.2f} win {(g.r > 0).mean():.0%} worst {g.r.min():+.1f}%")
        for name, a, z in ERAS:
            x = g.r[(g.a.dt.year >= a) & (g.a.dt.year <= z)]
            if len(x):
                out.append(f"    {name:6s} n {len(x):2d} mean {x.mean():+.2f}% win {(x > 0).mean():.0%}")
    out.append("")
open("engine/reports/seasonal3.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
