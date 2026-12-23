# Longer expiries for the rule: the latest expiry within 3 or 5 sessions (weekly) instead of 1-2, same 0.20 delta and
# triggers; one call at a time until its expiry. New ThetaData chains fetched serially. Output: engine/reports/swing_cc_dte.txt
import engine.experiments.swing_wheel.swing_cc_intraday as I
from engine.experiments.swing_wheel.swing_cc_assign import go
I.FETCH = True
go('rule (1-2 sessions)', physical='buyback', prem=.008)
for s in (3, 5):
    for p in (.008, .012, .016):
        go(f'{s} sessions, bid >= {p:.1%}', physical='buyback', prem=p, ses=s, far=True)
        go(f'{s} sessions, bid >= {p:.1%}, skip up >= 10%', physical='buyback', prem=p, ses=s, far=True, max_up=.10)
