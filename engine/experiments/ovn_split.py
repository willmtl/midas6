"""Overnight return by night type (video obY8l6-sTnY, "S&P 500 overnight trades: weekdays vs weekends vs holidays"):
close -> next open, split into weekday nights (next session is the next calendar day), weekends (Friday -> Monday)
and holiday nights (a closed weekday in between). The video (2014 - 2026-09, no costs): weekday +0.036% PF 1.30,
weekend +0.011% PF 1.07, holiday -0.042% PF 0.77 (n 121); it suggests trading weekday nights only.
Here per era and ticker, mean bp, t, win, PF, top-10% share; then books (1 bp a round trip): all nights vs weekday only.
  deck-stack exec backend -- env PYTHONPATH=/app python -W ignore engine/experiments/ovn_split.py"""
import numpy as np
import pandas as pd
from engine import data

ERAS = (("93-13", "1993", "2013"), ("14-19", "2014", "2019"), ("20-23", "2020", "2023"), ("24+", "2024", "2026"))
out = [__doc__.splitlines()[0], ""]
for tk in ("SPY", "QQQ", "IWM"):
    b = data.bars(tk, "1993-01-01")
    r = (b.adj_open / b.adj_close.shift() - 1).dropna()
    gap = (r.index.to_series().diff().dt.days).reindex(r.index)
    prev_wd = pd.Series(b.index.weekday, b.index).shift().reindex(r.index)
    kind = np.where(gap == 1, "weekday", np.where((gap == 3) & (prev_wd == 4), "weekend", "holiday"))
    out.append(tk)
    for k in ("weekday", "weekend", "holiday"):
        for name, a, z in ERAS:
            x = r[kind == k][a:z] * 1e4
            if len(x) < 10:
                continue
            pf = x[x > 0].sum() / -x[x < 0].sum()
            top = x.nlargest(max(len(x) // 10, 1)).sum() / x.sum() if x.sum() > 0 else np.nan
            out.append(f"  {k:8s} {name:6s} n {len(x):5d} mean {x.mean():+6.2f} bp t {x.mean() / x.std() * np.sqrt(len(x)):+5.2f} "
                       f"win {(x > 0).mean():4.0%} PF {pf:4.2f} top10% {top:5.0%}")
    for name, a, z in ERAS:
        s = {}
        for lab, m in (("all nights", kind != ""), ("weekday only", kind == "weekday"), ("no holidays", kind != "holiday")):
            d = (r.where(m, 0) - np.where(m, 1e-4, 0))[a:z]
            s[lab] = f"{d.mean() / d.std() * np.sqrt(252):+.2f}"
        out.append(f"  book Sharpe {name}: " + ", ".join(f"{k} {v}" for k, v in s.items()))
    out.append("")
open("engine/reports/ovn_split.txt", "w").write("\n".join(out) + "\n")
print("\n".join(out))
