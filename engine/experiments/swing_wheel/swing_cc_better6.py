# (a) Strike by moneyness (spot x 1.03..1.06) instead of 0.20 delta, rule triggers. (b) The 2-green leg with one more 1h
# condition (day move, RSI, EMA20 extension, hour, trade up), RSI > 78 leg kept. Output: engine/reports/swing_cc_better6.txt
import engine.experiments.swing_wheel.swing_cc_intraday as I
from engine.experiments.swing_wheel.swing_cc_intraday import green
from engine.experiments.swing_wheel.swing_cc_assign import go
I.FETCH = True
go('rule', physical='buyback', prem=.008)
for m in (.03, .04, .05, .06):
    for p in (.005, .008):
        I.OTM = m; go(f'strike +{m:.0%} OTM, bid >= {p:.1%}', physical='buyback', prem=p)
I.OTM = None
g2 = green(2)
X = {'day >= +2%': lambda f: f.day >= .02, 'day >= +4%': lambda f: f.day >= .04, 'day < +2%': lambda f: f.day < .02,
     '1h RSI > 60': lambda f: f.rsi > 60, '1h RSI < 60': lambda f: f.rsi < 60, 'EMA20 ext > 1 ATR': lambda f: f.ext > 1,
     'EMA20 ext > 2 ATR': lambda f: f.ext > 2, 'after 13:00': lambda f: f.end.dt.hour >= 13, 'before 13:00': lambda f: f.end.dt.hour < 13,
     'trade up > 0': lambda f: f.up > 0, 'trade up < 0': lambda f: f.up < 0}
for k, c in X.items():
    go(f'2 green & {k}', physical='buyback', prem=9, legs=((lambda f, c=c: g2(f) & c(f), .008),))
