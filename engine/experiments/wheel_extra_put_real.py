"""The extra 7-day put on real 2020+ chains in the form the synthetic crash test favours (no IV gate, every held-no-call
day, delta 0.10/0.15/0.20, x2/x3), then: 1) IBKR costs ($0.65 per contract per leg, fills 0/25/50% of the spread worse
than bid/ask); 2) overnight gap shocks of -10% / -20% on every open day (shares + extra puts at intrinsic, Reg T maintenance
after the gap vs equity); 3) 21-day block bootstrap of daily returns, 2,000 paths of the sample's length: CAGR percentiles and
the odds of a -20% / -30% drawdown, vs the plain wheel and plain leverage."""
import numpy as np
import pandas as pd
from engine.experiments.wheel_overlay_grid import EQ
from engine.experiments.wheel_gated_put_check import path, gate, HN, held, sess, S, E0, edge, fs, IS, OOS, LOG

P1 = lambda dl: (('P', dl, -1),)
row = lambda g: f"{fs(g)} edge {edge(g, 'all'):+.2f} IS {edge(g[IS], 'is'):+.2f} OOS {edge(g[OOS], 'oos'):+.2f}"
keep = {}
print("1) no gate, every held-no-call day:")
for dl in (0.10, 0.15, 0.20):
    for k in (2, 3):
        g, _ = path(HN, k=k, legs=P1(dl))
        keep[f"put {dl:.2f} x{k}"] = g
        print(f"  put {dl:.2f} x{k}: {row(g)}", flush=True)

print("2) costs ($0.65/contract/leg; slip = share of the spread past bid/ask):")
for name, m, k, dl in (('no gate put 0.10 x2', HN, 2, 0.10), ('no gate put 0.15 x2', HN, 2, 0.15), ('no gate put 0.20 x2', HN, 2, 0.20),
                       ('gate put 0.20 x2', gate(0), 2, 0.20)):
    for slip in (0, 0.25, 0.5):
        g, _ = path(m, k=k, legs=P1(dl), fee=0.65, slip=slip)
        print(f"  {name} fee 0.65 slip {slip:.2f}: {row(g)}", flush=True)

print("3) overnight gap shock on every day an extra put is open (wheel at 1.0x, fully in shares when held):")
for name, m, k, dl in (('no gate put 0.10 x2', HN, 2, 0.10), ('no gate put 0.15 x2', HN, 2, 0.15), ('no gate put 0.20 x2', HN, 2, 0.20),
                       ('no gate put 0.20 x3', HN, 3, 0.20)):
    path(m, k=k, legs=P1(dl))
    for gap in (0.10, 0.20):
        worst_loss, worst_req = 0, 0
        for d, x, ks, kl, size in LOG:
            for day in sess[(sess >= d) & (sess < x)]:
                s2, e = S[day] * (1 - gap), E0[day]
                lp = size * (max(ks - s2, 0) - max(ks - S[day], 0) - (max(kl - s2, 0) - max(kl - S[day], 0) if kl else 0))
                e2 = e * (1 - gap) - lp
                rq = 0.25 * e * (1 - gap) + size * ((ks - kl) if kl else max(ks - s2, 0) + max(0.2 * s2 - max(s2 - ks, 0), 0.1 * ks))
                worst_loss, worst_req = max(worst_loss, 1 - e2 / e), max(worst_req, rq / e2)
        print(f"  {name} gap -{gap:.0%}: worst one-night loss {worst_loss:.1%} of equity | maintenance / equity after {worst_req:.2f}", flush=True)

print("4) 21-day block bootstrap, 2,000 paths (CAGR p5 / p50 / p95 | P(max DD < -20%) / P(< -30%)):")
rng = np.random.default_rng(0)
n, B = len(sess), 21
starts = rng.integers(0, n - B + 1, size=(2000, n // B + 1))
for name, g in (('plain wheel 1.0x', E0), ('plain wheel 1.3x', EQ[1.3]), ('plain wheel 1.5x', EQ[1.5]), *keep.items()):
    r = g.pct_change().fillna(0).values
    p = np.stack([np.concatenate([r[s:s + B] for s in row_])[:n] for row_ in starts])
    eq = np.cumprod(1 + p, axis=1)
    cg = eq[:, -1] ** (252 / n) - 1
    dd = (eq / np.maximum(np.maximum.accumulate(eq, axis=1), 1) - 1).min(axis=1)   # DD from the start equity 1.0
    print(f"  {name:18s} {np.percentile(cg, 5) * 100:6.1f} / {np.median(cg) * 100:5.1f} / {np.percentile(cg, 95) * 100:5.1f} | "
          f"{(dd < -0.2).mean():.0%} / {(dd < -0.3).mean():.0%}", flush=True)
