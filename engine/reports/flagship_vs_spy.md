# Flagship vs SPY: is the Oct-Dec 2026 loss a SPY effect?

Script: `engine/experiments/swing_wheel/flagship_vs_spy.py`. Flagship 2016-09..2026-12-01 (bad 12-31 row dropped), SPY via yfinance. 122 months.

- Correlation with SPY: 0.47 monthly and daily. Flagship is part market beta, part its own edge.

Flagship monthly return by SPY month:

| SPY month | n | mean | median | win |
|---|---|---|---|---|
| < -3% | 18 | -1.9% | -2.2% | 22% |
| -3..0% | 19 | +3.7% | +1.2% | 63% |
| 0..3% | 45 | +3.8% | +2.3% | 69% |
| > +3% | 40 | +10.0% | +8.2% | 90% |

By SPY vs 200d at month start: above 105 months, median +2.0%, win 65%; below 17 months, median +10.9%, win 88% (rebound months).

Recent: 2025-06..2026-06 strong with SPY up (e.g. 2026-05 +21.6% on SPY +5.3%). 2026-07 -8.5% (SPY 0.0), 2026-09 -0.3% (SPY -0.3), 2026-10 -3.6% (SPY -0.9), 2026-11 -6.1% (SPY -3.0), 2026-12 to 12-01 only.

Findings:
- Partly SPY: flagship needs SPY up months; its big wins come when SPY > +3% (median +8.2%). SPY has been flat to down since June 2026, no +3% month except Aug (flagship +9.6%).
- But Oct (-3.6% on SPY -0.9%) and July (-8.5% on SPY flat) are worse than its typical flat/down-small month (median +1.2%, win 63%): underperformance beyond beta.
- SPY never below 200d in this run, so the rotation kept flagship on; the 200d switch would not have cut it.
