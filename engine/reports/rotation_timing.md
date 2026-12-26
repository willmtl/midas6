# When to hold growth, cyclical or safety: timing rules tested standalone (2026-12-26)

User: "i need a way to know when to buy growth, when to buy cyclical and when to buy safety".
Script `engine/experiments/rotation_timing.py`, output `rotation_timing.txt`.

Setup:
- Monthly allocation, 2006-01 to 2026-12 (252 months). Sector bars are cached from 2005 only, so the 2000-02 crash is not covered.
- Groups (sector SPDRs, dividends included, equal weight inside each group):
  - growth = XLK + XLY
  - cyclical = XLF + XLI + XLE + XLB
  - safety = XLP + XLV + XLU
- The signal is read at the month-end close and held for the next month, at 5 bp per switch.
- Sharpe is over T-bills (DTB3).

Rules:
- Economic cycle: safety if the unemployment trigger fires (3-month average >= 12-month low + 0.3, release lag 1 month) or the 10y-3m curve is inverted. Cyclical if the curve is > 1.5. Growth otherwise.
- Trend: growth while SPY > its 10-month average, safety below it.
- Momentum: hold the group with the best 6- or 12-month return.
- Dual: momentum while SPY is above its 10-month average, safety below it.
- Classic: the gauges from goal_rotation (XLY/XLP, HYG/IEF, IWM/QQQ vs their 200-day averages).

| rule | CAGR | Sharpe | max DD | 2006-15 | 2016-26 | ex best 10 months | placebo p |
|---|---|---|---|---|---|---|---|
| SPY | 10.7% | 0.64 | -50.8% | 7.2 / 0.46 | 14.1 / 0.81 | 0.37 | |
| equal 3 groups, no timing | 12.4% | 0.76 | -47.1% | 9.5 / 0.62 | 15.0 / 0.89 | 0.50 | |
| always growth | 14.9% | 0.77 | -49.0% | 11.4 / 0.66 | 18.1 / 0.85 | 0.49 | |
| always safety | 10.8% | 0.79 | -32.7% | 10.7 / 0.87 | 10.8 / 0.71 | 0.54 | |
| economic cycle | 9.1% | 0.53 | -37.0% | 5.3 / 0.35 | 12.6 / 0.68 | 0.19 | 0.94 |
| trend | 12.4% | 0.76 | -37.0% | 10.9 / 0.77 | 13.8 / 0.76 | 0.51 | 0.36 |
| momentum 6m | 10.1% | 0.60 | -40.2% | 6.4 / 0.45 | 13.5 / 0.70 | 0.31 | 0.65 |
| momentum 12m | 10.8% | 0.64 | -38.1% | 8.1 / 0.54 | 13.3 / 0.72 | 0.37 | 0.45 |
| dual | 10.8% | 0.67 | -36.1% | 7.8 / 0.57 | 13.6 / 0.75 | 0.39 | 0.44 |
| classic | 9.6% | 0.56 | -37.5% | 7.3 / 0.50 | 11.8 / 0.61 | 0.27 | 0.82 |

- No rule picks the next month's best group more often than chance: 29-35% vs 33%.
- Circular-shift placebo: every rule is no better than its own calls shifted in time (p 0.36-0.94).
- When trend says safety (51 months), growth still did better the next month: +1.9% mean vs +0.8% for safety.
- The trend rule's smaller drawdown comes from 2008 alone (-21.4% vs SPY -36.8%). It gave up return in most other years.

## Verdict
None of these signals tells you which group to buy. For return, hold growth. For a smoother ride, hold all three equally, or add safety as a fixed share. The 10-month trend rule is the only one that matches equal weight (same CAGR, drawdown -37% vs -47%), but its edge is one crash, and the placebo says that is not skill. This matches goal_rotation (classic gauges on the stack): refuted.

## Do the groups just move together? (follow-up, same data, 2006-2026 monthly)
- Correlation: growth / cyclical 0.74, growth / safety 0.58, cyclical / safety 0.66. All three have the same sign in 65% of months, and in 92% of months when SPY moves more than 5%.
- SPY down > 5% (n 24): growth -8.5%, cyclical -9.3%, safety -4.2%. Safety falls about half as much: it is lower beta, not a hedge.
- The gap is still large: best minus worst group is 4.0% per month (median) and 15.1% per year (median).
- So rotation fails because the gap can't be predicted (hit rate is at chance), not because it is small.
