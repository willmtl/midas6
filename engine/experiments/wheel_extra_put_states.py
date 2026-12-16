"""Does the extra 7-day put / bull put (best on held-no-call days, wheel_extra_put_wing) also pay in the wheel's other
states: its own short put open (cash), a call open on held shares, or every day? Same fees (0.65/leg, slip 0.25), edge vs
the leverage frontier at equal DD, IS <= 2023 / OOS 2024+, and the one-night gap shock (wheel counted fully in shares,
so the cash-state loss is slightly overstated)."""
exec(open('engine/experiments/wheel_extra_put_wing.py').read().split('\nfor name, legs, k in')[0])
from engine.experiments.wheel_overlay_grid import SIT

print('state share of sessions:', {s: f"{SIT[s].mean():.0%}" for s in ('held no call', 'put open', 'call open')})
for state in ('put open', 'call open', 'any', 'held'):
    m = (SIT['held no call'] | SIT['put open'] | SIT['call open']) if state == 'any' else (SIT['held no call'] | SIT['call open']) if state == 'held' else SIT[state]
    for name, legs in (('put 0.10 x2', (('P', 0.10, -1),)), ('bull put 0.10/0.02 x2', (('P', 0.10, -1), ('P', 0.02, 1)))):
        g, _ = path(m, k=2, legs=legs, fee=0.65, slip=0.25)
        print(f"  {state:10s} {name:22s} {row(g)} | {gaps()}", flush=True)
