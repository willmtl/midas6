"""Held-shares bull put 0.10/0.02: other down/up splits (2.5/1.5, 4/0 = down-only at 4, 3/0.5), the down 3 / up 1 tilt times
the vol ratio (RV20 / expanding median, clipped 0.5-4), and down 3 / up 1 on the 12 subsample masks (10% of held days
dropped) against fixed 2, as in wheel_held_spread_subsample.py."""
import numpy as np
from engine.experiments.wheel_gated_put_check import path, S, sess, fs, edge, IS, OOS, E0
from engine.experiments.wheel_overlay_grid import SIT

H = SIT['held no call'] | SIT['call open']
dn = (S.reindex(sess).pct_change() < 0).reindex(H.index).fillna(False)
rv = S.pct_change().rolling(20).std(); r = (rv / rv.expanding(60).median()).fillna(1)
legs = (('P', 0.10, -1), ('P', 0.02, 1))
tilt = lambda a, b: (lambda d: a if dn.get(d, False) else b)
run = lambda m, k: path(m, k=k, legs=legs, fee=0.65, slip=0.25)[0]
line = lambda g: f"{fs(g)} edge {edge(g, 'all'):+.2f} IS {edge(g[IS], 'is'):+.2f} OOS {edge(g[OOS], 'oos'):+.2f}"
print(f'plain wheel {fs(E0)}')
for name, k in (('down 2.5 / up 1.5', tilt(2.5, 1.5)), ('down 4 / up 0', tilt(4, 0)), ('down 3 / up 0.5', tilt(3, 0.5)),
                ('down 3 / up 1 x vol', lambda d: float(np.clip(tilt(3, 1)(d) * r[d], 0.5, 4)))):
    print(f"{name:22s} {line(run(H, k))}", flush=True)
for seed in range(12):
    m = H & (np.random.default_rng(seed).random(len(H)) > 0.10)
    print(f"seed {seed:2d} fixed 2 {line(run(m, 2))} | down 3 / up 1 {line(run(m, tilt(3, 1)))}", flush=True)
