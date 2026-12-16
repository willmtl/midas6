"""Held-shares bull put 0.10/0.02 (fee 0.65, slip 0.25) sized by QQQ 20-day realized vol at entry: k = 2 x median RV / RV
(smaller in high vol) or k = 2 x RV / median RV (bigger in high vol), clipped 0.5-4. The median is the expanding median up
to that day (no look-ahead). All held days and the bad 10%-dropped masks (seeds 5, 6, 8); fixed k 2 for reference."""
import numpy as np
from engine.experiments.wheel_gated_put_check import path, fs, edge, IS, OOS, E0, S
from engine.experiments.wheel_overlay_grid import SIT

SEEDS = (0, 1, 2, 3, 4, 7, 9, 10, 11)   # second run; the first run used (None, 5, 6, 8)
H = SIT['held no call'] | SIT['call open']
rv = S.pct_change().rolling(20).std()
r = (rv / rv.expanding(60).median()).fillna(1)
sizes = {'high vol big': lambda d: float(np.clip(2 * r[d], 0.5, 4))}
print(f"plain wheel {fs(E0)}")
for seed in SEEDS:
    m = H if seed is None else H & (np.random.default_rng(seed).random(len(H)) > 0.10)
    for name, k in sizes.items():
        if seed is not None and name == 'fixed 2':
            continue
        g, _ = path(m, k=k, legs=(('P', 0.10, -1), ('P', 0.02, 1)), fee=0.65, slip=0.25)
        print(f"seed {str(seed):4s} {name:12s} {fs(g)} edge {edge(g, 'all'):+.2f} IS {edge(g[IS], 'is'):+.2f} OOS {edge(g[OOS], 'oos'):+.2f}", flush=True)
