# 0.20-delta 1-2 DTE call after 2 or 3 green 4h bars, as the only trigger (1h legs off: prem=9, rsi=1000), sold at the
# next 1h bar close; bid floors 0 / 0.5% / 0.8%; plain and with the skip-when-up-10% filter. Missing chains fetched.
# Output: engine/reports/swing_cc_h4.txt
import engine.experiments.swing_wheel.swing_cc_intraday as I
from engine.experiments.swing_wheel.swing_cc_assign import go
I.FETCH = True
go('rule (1h 2 green or RSI > 78)', physical='buyback', prem=.008)
for n in (2, 3):
    sg = lambda f, n=n: f[[f'h4_g{k}' for k in range(n)]].all(axis=1)
    for p in (0, .005, .008):
        go(f'h4 {n} green only, bid >= {p:.1%}', physical='buyback', prem=9, rsi=1000, legs=((sg, p),))
        go(f'h4 {n} green only, bid >= {p:.1%}, skip up >= 10%', physical='buyback', prem=9, rsi=1000, legs=((sg, p),), max_up=.10)
