#!/usr/bin/env python3
"""BUYBACK COMBO robustness (2021+). Leads from buyback_combo.py: shrinking shares (YoY < -2%) or top-quintile buyback cash,
then the top half by size and the bottom half by 12m vol / top half by dividend yield. Checks: by year vs SPY, excess
t vs SPY, shrink threshold 0/-1/-2/-4%, placebo (same count drawn at random from the same cuts on all stocks, 2000x).
Run: deck-stack exec backend -- python -u buyback_combo_check.py   (needs _bb/buyback_combo_panel.csv)"""
import os
import numpy as np, pandas as pd

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "engine/.cache/backend/bb")
COST = 0.002
d = pd.read_csv(os.path.join(D, "buyback_combo_panel.csv"), parse_dates=["fd"])
spy = d.groupby("fd").spy3.first() if "spy3" in d else None


def half(g, f, hi):
    m = g.groupby("fd")[f].transform("median")
    return g[(g[f] > m) if hi else (g[f] <= m)]


def cut(g, a, b):
    return half(half(g.dropna(subset=[a[0], b[0]]), a[0], a[1]), b[0], b[1])


def stats(s):
    eq = (1 + s).cumprod()
    return dict(cagr=(eq.iloc[-1] ** (4 / len(s)) - 1) * 100, sh=s.mean() / s.std() * 2, dd=((eq / eq.cummax().clip(lower=1)).min() - 1) * 100)


LEADS = {"shrink + low vol + large": (lambda x: x.ns < -0.02, ("vol", False), ("size", True)),
         "shrink + large + dividend": (lambda x: x.ns < -0.02, ("size", True), ("divy", True)),
         "buyback cash top5 + low vol + large": (lambda x: x.pbq == 5, ("vol", False), ("size", True))}
rng = np.random.default_rng(0)
for name, (base, a, b) in LEADS.items():
    g = cut(d[base(d)], a, b)
    s = g.groupby("fd").r3.mean() - COST
    ex = s - spy.reindex(s.index)
    yr = pd.DataFrame({"book": s, "SPY": spy.reindex(s.index)}).groupby(s.index.year).apply(lambda x: ((1 + x).prod() - 1) * 100)
    print(f"\n== {name}: names/qtr {g.groupby('fd').size().median():.0f}  " +
          "  ".join(f"{k} {v:.2f}" for k, v in stats(s).items()) +
          f"  | SPY " + "  ".join(f"{k} {v:.2f}" for k, v in stats(spy.reindex(s.index)).items()) +
          f"\n   excess vs SPY {ex.mean() * 400:.2f}%/yr  t {ex.mean() / ex.std() * np.sqrt(len(ex)):.2f}  hit {(ex > 0).mean() * 100:.0f}%")
    print("   by year:", "  ".join(f"{y}: {r.book:.1f} vs {r.SPY:.1f}" for y, r in yr.iterrows()))
    # placebo: same names-per-quarter drawn at random from the same cuts on all stocks
    pool, k = cut(d, a, b), g.groupby("fd").size()
    sims = []
    for _ in range(2000):
        r = pool.groupby("fd").apply(lambda x: x.r3.sample(min(len(x), int(k.get(x.name, 0))), random_state=rng.integers(1e9)).mean()
                                     if k.get(x.name, 0) else np.nan).dropna() - COST
        sims.append(r.mean() / r.std() * 2)
    print(f"   placebo Sharpe median {np.median(sims):.2f}  95th {np.percentile(sims, 95):.2f}  p {(np.array(sims) >= stats(s)['sh']).mean():.3f}")
    if "ns" in str(base.__code__.co_consts):
        pass
    for th in (0, -0.01, -0.04):
        g2 = cut(d[d.ns < th], a, b) if name.startswith("shrink") else None
        if g2 is not None:
            s2 = g2.groupby("fd").r3.mean() - COST
            print(f"   shrink < {th:+.0%}: " + "  ".join(f"{k} {v:.2f}" for k, v in stats(s2).items()))
