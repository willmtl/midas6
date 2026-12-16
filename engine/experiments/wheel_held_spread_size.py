"""Held-shares bull put 0.10/0.02 (fee 0.65, slip 0.25) at size k = 1 / 1.5 / 2 per 100 shares of equity, on all held days
and on the three random 10%-dropped masks (seeds 5, 6, 8 of wheel_held_spread_subsample) that hit -15% drawdowns."""
import numpy as np
from engine.experiments.wheel_gated_put_check import path, fs, edge, IS, OOS, E0
from engine.experiments.wheel_overlay_grid import SIT

H = SIT['held no call'] | SIT['call open']
print(f"plain wheel {fs(E0)}")
for seed in (None, 5, 6, 8):
    m = H if seed is None else H & (np.random.default_rng(seed).random(len(H)) > 0.10)
    for k in (1, 1.5, 2):
        g, _ = path(m, k=k, legs=(('P', 0.10, -1), ('P', 0.02, 1)), fee=0.65, slip=0.25)
        print(f"seed {str(seed):4s} k {k:3} {fs(g)} edge {edge(g, 'all'):+.2f} IS {edge(g[IS], 'is'):+.2f} OOS {edge(g[OOS], 'oos'):+.2f}", flush=True)
