"""Held-shares bull put 0.10/0.02 x2 (all held days, fee 0.65, slip 0.25): early exits via path(roll=...): take50 = close
when the short put's mid is half its entry bid; stopN = close both legs once QQQ closes N% under the entry close."""
from engine.experiments.wheel_gated_put_check import path, fs, edge, IS, OOS, E0, LOG
from engine.experiments.wheel_overlay_grid import SIT

print(f"plain wheel {fs(E0)}")
for roll in (None, 'take50', 'stop2', 'stop3', 'stop5'):
    g, _ = path(SIT['held no call'] | SIT['call open'], k=2, legs=(('P', 0.10, -1), ('P', 0.02, 1)), fee=0.65, slip=0.25, roll=roll)
    print(f"{str(roll):7s} {fs(g)} edge {edge(g, 'all'):+.2f} IS {edge(g[IS], 'is'):+.2f} OOS {edge(g[OOS], 'oos'):+.2f} n {len(LOG)}", flush=True)
