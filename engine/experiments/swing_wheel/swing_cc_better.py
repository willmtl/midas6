# Can the covered-call rule (swing_cc_intraday.combined, buyback settlement) do better? Strike delta per leg, bid floor
# at other deltas. Output: engine/reports/swing_cc_better.txt
from engine.experiments.swing_wheel.swing_cc_assign import go
go('rule (0.20, bid >= 0.8%)', physical='buyback', prem=.008)
for dt in (.10, .15, .25, .30):
    for p in (.006, .008, .010, .012): go(f'delta {dt:.2f}, bid >= {p:.1%}', physical='buyback', prem=p, dt=dt)
for d1, d2 in ((.20, .15), (.20, .25), (.20, .30), (.25, .20), (.15, .20), (.25, .30)):
    go(f'2-green leg {d1:.2f}, RSI leg {d2:.2f}', physical='buyback', prem=.008, dt=d1, dt2=d2)
