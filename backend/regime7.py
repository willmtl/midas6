# robustness of the Sharpe-2 blends: weight neighbourhood, tails, best-day dependence, yearly
import numpy as np, pandas as pd
from regime6 import S, blend, lev, row

def sh(x): return x.mean() / x.std() * np.sqrt(252)
C = {"wheel 70/mix 10/flag 20 1.5x": (.7, .1, .2, 0, 0), "wheel 45/mix 10/flag 15/GLD 15/MF 15 1.5x": (.45, .1, .15, .15, .15)}
if __name__ == "__main__":
    print("weight grid wheel/mix/flag (no GLD/MF), 1.5x: Sharpe 2020-03+ | min over 2 periods")
    for f in (.1, .15, .2, .25, .3):
        cells = []
        for mx in (0, .1, .2):
            b = lev(blend([S[c] for c in S], np.array([1 - f - mx, mx, f, 0, 0])), 1.5)
            cells.append(f"mix {mx:.1f}: {sh(b):.2f}|{min(sh(b[:'2023']), sh(b['2024':])):.2f}")
        print(f"flag {f:.2f}  " + "  ".join(cells))
    for nm, w in C.items():
        b = lev(blend([S[c] for c in S], np.array(w)), 1.5)
        mo = (1 + b).resample("ME").prod() - 1
        yr = (1 + b).resample("YE").prod() - 1
        top = b.sort_values()
        print(f"\n{nm}")
        print(f"  worst day {top.iloc[0] * 100:.1f}%  worst month {mo.min() * 100:.1f}%  neg months {(mo < 0).mean() * 100:.0f}%  best month {mo.max() * 100:.1f}%")
        print(f"  Sharpe all {sh(b):.2f}, without best 5 days {sh(top.iloc[:-5]):.2f}, without best 10 {sh(top.iloc[:-10]):.2f}, best+worst 10 cut {sh(top.iloc[10:-10]):.2f}")
        print("  years: " + "  ".join(f"{d.year} {v * 100:+.0f}% sh {sh(b[str(d.year)]):.2f}" for d, v in yr.items()))
        print("  rolling 252d Sharpe min/median: %.2f / %.2f" % tuple(b.rolling(252).apply(sh).dropna().quantile([0, .5])))
    print("\nexcluding 2020 (window starts at the COVID low): 2021+")
    row("mix", S.mix["2021":])
    for nm, w in C.items():
        row(nm, lev(blend([S[c] for c in S], np.array(w)), 1.5)["2021":])
