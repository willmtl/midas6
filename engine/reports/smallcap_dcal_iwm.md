# Weekly double calendar on IWM (small caps), 2026-12-24

Question (user: "try everything that worked before but on small cap"): does the live weekly double calendar (0.15-delta ~7d short
put + call, same strikes ~30d long, closed at the short expiry, opened only when VIX closed > 13 the day before, traded at 15:30)
work on IWM, standalone and beside the live stack?

Code: `engine/experiments/smallcap/smallcap_dcal.py IWM` (copy of dcal_1530.py with the ticker as a parameter). 15:50 pass for
cycle days, then the 15:30 NBBO fetched on those days only (`dcal_tod/IWM/*_1530`). Return on debit per cycle, fees in;
phi = fill as a share of the half-spread paid (0 = mid, 1 = natural). IS 2020-2023, OOS 2024+.

## Measured spreads (15:30)
Natural entry costs 1.3% of debit (median), exit 0.8% (15:50: 2.6% / 1.7%). The IWM chain is as tight as QQQ's
(see smallcap_etf_liquidity.md), so fills are not the problem.

## Per cycle, 15:30, VIX > 13 (311 cycles)
| fill | median | mean | win | top 5 / sum | sum without top 5 | IS median | OOS median |
|---|---|---|---|---|---|---|---|
| mid | +1.52% | +2.44% | 52% | 54% | +3.48 | +1.70% | +1.34% |
| 25% of spread | +1.01% | +1.81% | 51% | 70% | +1.68 | +1.09% | +1.01% |
| half spread | +0.68% | +1.19% | 51% | 105% | -0.17 | +0.49% | +0.68% |
| natural | -0.29% | -0.05% | 50% | n/a | -3.84 | -0.63% | -0.29% |

Tails: worst cycles -90% -75% -71%; best +171% (2020) +62% +57%. At half spread the top 5 cycles are more than all the profit.
Per year (25% of spread, median): 2020 +7.0%, 2021 -5.4%, 2022 +0.1%, 2023 -4.3%, 2024 +6.6%, 2025 +1.0%, 2026 -3.9%:
the median cycle loses in 3 of 7 years, and 2020 alone gives most of the in-sample mean.
For comparison, the QQQ calendar at 15:30 makes +1.08% median per cycle at the natural fill (memory d-trade-1530); IWM makes -0.29%.

## Beside the live stack (3 calendars = 3% of stack equity per week, booked on the exit day)
Weekly correlation of the IWM calendar alone with the stack: +0.04.
| | all CAGR / Sharpe / DD | IS | OOS |
|---|---|---|---|
| live stack | 44.90% / 2.36 / -10.98% | 46.77% / 2.53 / -7.27% | 44.11% / 2.24 / -9.19% |
| + 3 IWM calendars, 25% fill | 48.26% / 2.44 / -10.98% | 49.28% / 2.54 / -9.33% | 48.60% / 2.39 / -8.68% |
| + 3 IWM calendars, half fill | 47.00% / 2.39 / -10.98% | 47.93% / 2.48 / -9.90% | 47.45% / 2.34 / -8.69% |
| IWM calendars alone (3%/wk of a flat 1M) 25% fill | 6.37% / 0.50 / -22.18% | 2.62% / 0.31 / -18.78% | 11.44% / 0.67 / -22.18% |

## Verdict: NOT ADOPTED
The small Sharpe gain beside the stack rests on a few big cycles: at a realistic half-spread fill the profit without the top 5
cycles is negative, the in-sample Sharpe goes down (2.53 to 2.48) with a deeper drawdown (-7.3% to -9.9%), and the natural fill
loses. IWM's tight chain doesn't make up for the weaker weekly edge: the 0.15-delta strikes get run over more often than on QQQ.
The live stack already holds 3 QQQ calendars; replacing or adding IWM ones isn't justified.
