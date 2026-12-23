# Higher delta (more premium) plus the max_up skip from swing_cc_better3: the 0.25/0.30 deltas lost OOS on trades near
# the target; skipping sales once the trade is up may keep the premium without the capped winners.
# Output: engine/reports/swing_cc_better4.txt
from engine.experiments.swing_wheel.swing_cc_assign import go
go('rule', physical='buyback', prem=.008)
for dt in (.25, .30):
    for p in (.008, .01):
        for u in (None, .10, .05):
            go(f'delta {dt:.2f} bid >= {p:.1%} skip up >= {u}', physical='buyback', prem=p, dt=dt, max_up=u)
