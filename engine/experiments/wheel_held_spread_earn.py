"""Held-shares bull put 0.10/0.02 x2 (fee 0.65, slip 0.25): skip held days inside the wheel's mega-cap earnings block
(the window where the wheel sells no new put), or sell only there."""
from engine.experiments.wheel_gated_put_check import path, fs, edge, IS, OOS, E0, LOG
from engine.experiments.wheel_overlay_grid import SIT, earn

H = SIT['held no call'] | SIT['call open']
print(f"plain wheel {fs(E0)} | held days in earnings block {(H & earn).sum()} of {H.sum()}")
for name, m in (('all held', H), ('skip earnings', H & ~earn), ('earnings only', H & earn)):
    g, _ = path(m, k=2, legs=(('P', 0.10, -1), ('P', 0.02, 1)), fee=0.65, slip=0.25)
    print(f"{name:14s} {fs(g)} edge {edge(g, 'all'):+.2f} IS {edge(g[IS], 'is'):+.2f} OOS {edge(g[OOS], 'oos'):+.2f} n {len(LOG)}", flush=True)
