"""Walk-forward choice among the held-no-call overlay sweeps (put / bull put on ATM put IV > call IV, risk reversal on every
held-no-call day; short delta x expiry x roll, all x2, marked daily via wheel_gated_put_check.path). Each year N from 2021 on
uses the variant (or none = plain final wheel) with the best CAGR edge vs the constant-leverage frontier on all data before
year N; the chosen variant's daily returns for year N are stitched together. Also: one pick on IS (<= 2023), held through
OOS (2024+). Every variant is pickled in overlay_cache, so a rerun after deck-stack's ~1 hour drop resumes."""
import numpy as np
import pandas as pd
from engine.experiments.wheel import stats
from engine.experiments.wheel_overlay_grid import cached, frontier
from engine.experiments.wheel_gated_put_check import path, gate, HN, E0, sess, IS, OOS, fs

STRUCT = {'put': lambda d: (('P', d, -1),), 'bull put': lambda d: (('P', d, -1), ('P', 0.05, 1)),
          'risk reversal': lambda d: (('P', d, -1), ('C', 0.20, 1))}
V = {(s, d, x, r): cached(f"wf {s} {d} {x}d {r}", lambda: path(HN if s == 'risk reversal' else gate(0), legs=STRUCT[s](d),
                                                               dte=x, roll=r)[0])
     for s in STRUCT for d in (0.15, 0.20, 0.25, 0.30) for x in (3, 7, 14, 21) for r in (None, 'wheel')}
V['none'] = E0
R = {k: v.pct_change().fillna(0) for k, v in V.items()}


def ed(v, m):
    s, (dd, c) = stats(v[m]), frontier(m)
    return (s['cagr'] - np.interp(-s['max_dd'], dd, c)) * 100


yrs = range(2021, sess[-1].year + 1)
pick, ret = {}, pd.Series(0.0, sess)
for y in yrs:
    past, cur = sess.year < y, sess.year == y
    curw = (sess >= sess[past][-1]) & (sess.year <= y)   # year y from the prior year-end close (stats drops period one)
    pick[y] = max(V, key=lambda k: ed(V[k], past))
    ret[cur] = R[pick[y]][cur]
    print(f"{y}: pick {pick[y]} (edge to {y - 1} {ed(V[pick[y]], past):+.2f}) | year {y} edge {ed(V[pick[y]], curw):+.2f}", flush=True)
wf, m = E0.iloc[0] * (1 + ret).cumprod(), sess >= sess[sess.year < yrs[0]][-1]   # from the 2020 year-end close
print(f"walk-forward 2021+: {fs(wf[m])} edge {ed(wf, m):+.2f} | plain wheel {fs(E0[m])}")
for k in ('put', 'bull put', 'risk reversal'):
    print(f"  fixed {k} 0.20 7d (the in-sample candidate): edge 2021+ {ed(V[(k, 0.20, 7, None)], m):+.2f}")
b = max(V, key=lambda k: ed(V[k], IS))
print(f"pick on IS: {b} (IS edge {ed(V[b], IS):+.2f}) | OOS {fs(V[b][OOS])} edge {ed(V[b], OOS):+.2f}")
oo = sorted(V, key=lambda k: -ed(V[k], OOS))
print("rank of the IS pick among OOS:", oo.index(b) + 1, "of", len(oo), "| OOS best", oo[0], f"{ed(V[oo[0]], OOS):+.2f}")
