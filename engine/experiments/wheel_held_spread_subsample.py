"""Fragility of the held-shares bull put 0.10/0.02 x2 (fee 0.65, slip 0.25): drop a random 10% of held days (seeded draws)
and see how CAGR / DD / edge move. A wide spread means the result hangs on which days happen to start a spread."""
import numpy as np
from engine.experiments.wheel_gated_put_check import path, fs, edge, IS, OOS, E0, LOG
from engine.experiments.wheel_overlay_grid import SIT

H = SIT['held no call'] | SIT['call open']
print(f"plain wheel {fs(E0)}")
for seed in range(12):
    m = H & (np.random.default_rng(seed).random(len(H)) > 0.10)
    g, _ = path(m, k=2, legs=(('P', 0.10, -1), ('P', 0.02, 1)), fee=0.65, slip=0.25)
    print(f"seed {seed:2d} {fs(g)} edge {edge(g, 'all'):+.2f} IS {edge(g[IS], 'is'):+.2f} OOS {edge(g[OOS], 'oos'):+.2f} n {len(LOG)}", flush=True)
