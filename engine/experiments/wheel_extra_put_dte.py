"""Days to expiry of the held-day extra bull put 0.10/0.02 x2 (wheel_extra_put_states best, 7 days): 2 / 4 / 14 days.
Short expiries exist on QQQ since late 2022 only, so pick() falls back to the nearest listed expiry before that."""
exec(open('engine/experiments/wheel_extra_put_wing.py').read().split('\nfor name, legs, k in')[0])
from engine.experiments.wheel_overlay_grid import SIT

H = SIT['held no call'] | SIT['call open']
for dte in (2, 4, 7, 14):
    for name, legs in (('put 0.10 x2', (('P', 0.10, -1),)), ('bull put 0.10/0.02 x2', (('P', 0.10, -1), ('P', 0.02, 1)))):
        g, _ = path(H, k=2, legs=legs, dte=dte, fee=0.65, slip=0.25)
        print(f"  {dte:2d}d {name:22s} {row(g)} | {gaps()}", flush=True)
