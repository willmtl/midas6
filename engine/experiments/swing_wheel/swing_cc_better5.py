# Last refinements: a bid floor on the RSI > 78 leg (it has none; +4.7 on 19 calls), and an IV >= k x 1h RV gate on the
# 2-green leg inside the combined rule. Output: engine/reports/swing_cc_better5.txt
from engine.experiments.swing_wheel.swing_cc_assign import go
go('rule', physical='buyback', prem=.008)
for p in (.004, .006, .008, .01): go(f'RSI leg bid >= {p:.1%}', physical='buyback', prem=.008, rsi_prem=p)
for k in (.8, 1.0, 1.2, 1.5): go(f'green leg IV >= {k} x RV', physical='buyback', prem=.008, ivrv=k)
