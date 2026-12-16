"""Held-shares bull put 0.10/0.02: sizing rules that might make the down-day tilt robust, each run on the 12 subsample
masks (seeds 0-11, 10% of held days dropped) against fixed 2. Rules: tilt x vol ratio, softer tilt 2.5/1.5, big-down-day
only (QQQ < -1% gets 3, else 2), 5-day return tilt (5d < 0 gets 3, else 1), vol ratio alone (2 x RV ratio)."""
import numpy as np
from engine.experiments.wheel_gated_put_check import path, S, sess, fs, edge, IS, OOS
from engine.experiments.wheel_overlay_grid import SIT

H = SIT['held no call'] | SIT['call open']
p = S.reindex(sess)
r1, r5 = p.pct_change(), p.pct_change(5)
rv = S.pct_change().rolling(20).std(); r = (rv / rv.expanding(60).median()).fillna(1)
g_ = lambda x, d: x.get(d, 0)
rules = {'fixed 2': 2,
         'tilt x vol': lambda d: float(np.clip((3 if g_(r1, d) < 0 else 1) * r[d], 0.5, 4)),
         'tilt 2.5/1.5': lambda d: 2.5 if g_(r1, d) < 0 else 1.5,
         'big down 3 else 2': lambda d: 3 if g_(r1, d) < -0.01 else 2,
         '5d down 3 / up 1': lambda d: 3 if g_(r5, d) < 0 else 1,
         'vol 2 x ratio': lambda d: float(np.clip(2 * r[d], 0.5, 4))}
legs = (('P', 0.10, -1), ('P', 0.02, 1))
res = {}
for seed in range(12):
    m = H & (np.random.default_rng(seed).random(len(H)) > 0.10)
    for name, k in rules.items():
        g = path(m, k=k, legs=legs, fee=0.65, slip=0.25)[0]
        res[seed, name] = (edge(g, 'all'), edge(g[IS], 'is'), edge(g[OOS], 'oos'), fs(g))
        print(f"seed {seed:2d} {name:18s} {res[seed, name][3]} edge {res[seed, name][0]:+.2f} IS {res[seed, name][1]:+.2f} OOS {res[seed, name][2]:+.2f}", flush=True)
print('rule | wins vs fixed 2 (all / IS / OOS) | mean edge all / IS / OOS | worst edge')
for name in rules:
    e = np.array([res[s, name][:3] for s in range(12)]); b = np.array([res[s, 'fixed 2'][:3] for s in range(12)])
    w = (e > b).sum(0)
    print(f"{name:18s} wins {w[0]:2d} / {w[1]:2d} / {w[2]:2d} | mean {e[:, 0].mean():+.2f} / {e[:, 1].mean():+.2f} / {e[:, 2].mean():+.2f} | worst {e[:, 0].min():+.2f}")
