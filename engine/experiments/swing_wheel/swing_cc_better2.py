# Extra sale legs on top of the covered-call rule (0.20 delta, 2 green + bid >= 0.8% or RSI > 78, buyback): more calls per
# trade without cutting profit? Each leg = (1h/4h signal, bid floor). Output: engine/reports/swing_cc_better2.txt
from engine.experiments.swing_wheel.swing_cc_assign import go
from engine.experiments.swing_wheel.swing_cc_intraday import green
L = {'1 green, bid >= 1.0%': (green(1), .010), '1 green, bid >= 1.2%': (green(1), .012),
     '3 green, bid >= 0.6%': (green(3), .006),
     'h1 RSI > 70, bid >= 0.8%': (lambda f: f.rsi > 70, .008), 'h1 RSI > 70, bid >= 1.0%': (lambda f: f.rsi > 70, .010),
     'h4 RSI > 70, bid >= 0.8%': (lambda f: f.h4_rsi > 70, .008), 'h4 RSI > 75, any bid': (lambda f: f.h4_rsi > 75, 0),
     'day >= +3%, bid >= 0.8%': (lambda f: f.day >= .03, .008), 'day >= +5%, any bid': (lambda f: f.day >= .05, 0),
     'h1 > EMA20 + 2 ATR, bid >= 0.8%': (lambda f: f.ext > 2, .008), 'h1 > BB upper, bid >= 0.8%': (lambda f: f.bb > 2, .008),
     'h4 2 green, bid >= 0.8%': (lambda f: f.h4_g0 & f.h4_g1, .008),
     'trade up >= 10%, bid >= 0.8%': (lambda f: f.up >= .10, .008), 'any bar, bid >= 1.5%': (lambda f: f.c > 0, .015)}
go('rule', physical='buyback', prem=.008)
for k, v in L.items(): go('+ ' + k, physical='buyback', prem=.008, legs=(v,))
