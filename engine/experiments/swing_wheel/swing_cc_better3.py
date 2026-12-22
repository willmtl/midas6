# Refinements from swing_cc_anatomy.py: skip sales once the trade is up a lot (10-15% bucket was weakest); a lower bid
# floor on the 2-green leg while the trade is below entry (all such calls won). Output: engine/reports/swing_cc_better3.txt
from engine.experiments.swing_wheel.swing_cc_assign import go
go('rule', physical='buyback', prem=.008)
for u in (.15, .10, .05): go(f'skip when trade up >= {u:.0%}', physical='buyback', prem=.008, max_up=u)
for p in (.004, .006): go(f'trade below entry: bid >= {p:.1%}', physical='buyback', prem=.008, prem_down=p)
go('skip up >= 10%, below entry bid >= 0.6%', physical='buyback', prem=.008, max_up=.10, prem_down=.006)
