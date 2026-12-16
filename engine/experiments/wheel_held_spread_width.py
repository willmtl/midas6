"""Held-shares bull put with a narrower wing, 0.10/0.05 at k 2 and 3 (fee 0.65, slip 0.25), vs 0.10/0.02 k 2: on all held
days and on the three 10%-dropped masks (seeds 5, 6, 8) that hit -15% drawdowns with the 0.02 wing."""
import numpy as np
from engine.experiments.wheel_gated_put_check import path, fs, edge, IS, OOS, E0
from engine.experiments.wheel_overlay_grid import SIT

H = SIT['held no call'] | SIT['call open']
print(f"plain wheel {fs(E0)}")
for seed in (None, 5, 6, 8):
    m = H if seed is None else H & (np.random.default_rng(seed).random(len(H)) > 0.10)
    for k in (2, 3):
        g, _ = path(m, k=k, legs=(('P', 0.10, -1), ('P', 0.05, 1)), fee=0.65, slip=0.25)
        print(f"seed {str(seed):4s} 0.10/0.05 k {k} {fs(g)} edge {edge(g, 'all'):+.2f} IS {edge(g[IS], 'is'):+.2f} OOS {edge(g[OOS], 'oos'):+.2f}", flush=True)
