"""Held-shares bull put 0.10/0.02 x2: sold only after QQQ down days, only after up days, or sized 3 / 1 by day direction
(and the reverse), against every held day. Day = QQQ close vs prior close on the entry day."""
import pandas as pd
from engine.experiments.wheel_gated_put_check import path, S, sess, fs, edge, IS, OOS, E0
from engine.experiments.wheel_overlay_grid import SIT

H = SIT['held no call'] | SIT['call open']
r = S.reindex(sess).pct_change()
dn, up = (r < 0).reindex(H.index).fillna(False), (r > 0).reindex(H.index).fillna(False)
legs = (('P', 0.10, -1), ('P', 0.02, 1))
print(f'plain wheel {fs(E0)}')
for name, mask, k in (('all held days k2', H, 2), ('down days only k2', H & dn, 2), ('up days only k2', H & up, 2),
                      ('down 3 / up 1', H, lambda d: 3 if dn.get(d, False) else 1),
                      ('down 1 / up 3', H, lambda d: 1 if dn.get(d, False) else 3)):
    g, _ = path(mask, k=k, legs=legs, fee=0.65, slip=0.25)
    print(f"{name:20s} {fs(g)} edge {edge(g, 'all'):+.2f} IS {edge(g[IS], 'is'):+.2f} OOS {edge(g[OOS], 'oos'):+.2f}", flush=True)
