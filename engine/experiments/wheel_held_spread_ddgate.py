"""Held-shares bull put 0.10/0.02 x2 (fee 0.65, slip 0.25), skipped while the plain wheel's own equity sits more than x%
under its running peak at that close (the tail came from spreads opened inside the wheel's drawdown). All held days and
the bad 10%-dropped masks (seeds 5, 6, 8)."""
import numpy as np
from engine.experiments.wheel_gated_put_check import path, fs, edge, IS, OOS, E0
from engine.experiments.wheel_overlay_grid import SIT

H, dd = SIT['held no call'] | SIT['call open'], E0 / E0.cummax() - 1
print(f"plain wheel {fs(E0)}")
for seed in (None, 5, 6, 8):
    m = H if seed is None else H & (np.random.default_rng(seed).random(len(H)) > 0.10)
    for x in (0.03, 0.05):
        g, _ = path(m & (dd > -x), k=2, legs=(('P', 0.10, -1), ('P', 0.02, 1)), fee=0.65, slip=0.25)
        print(f"seed {str(seed):4s} skip DD>{x:.0%} {fs(g)} edge {edge(g, 'all'):+.2f} IS {edge(g[IS], 'is'):+.2f} OOS {edge(g[OOS], 'oos'):+.2f}", flush=True)
