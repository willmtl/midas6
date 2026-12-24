# SPX AM- vs PM-settled overnight protection (list 8 #1)

Script: `engine/experiments/spx_am_pm.py`. Output: `spx_am_pm.txt`, rows `spx_am_pm_rows.csv`.

## Setup
81 monthly expirations (3rd Friday) 2020-01..2026-12. Buy a put spread at Thursday 15:50 (ThetaData NBBO, long at ask,
short at bid) on SPX (AM, settles at Friday SOQ) and SPXW (PM, Friday close), same strikes.
SOQ proxy = ^GSPC Thursday close x SPY Friday open / Thursday close (median |SOQ - Friday close| 0.50%).
ThetaData Standard does serve AM-settled SPX root quotes; no quote gaps.

## Result (% of spot, sum over 81 months)
| spread | AM P&L sum (IS / OOS) | PM P&L sum (IS / OOS) | AM pays on SPY overnight < -0.5% (n20) | PM pays on SPY full Fri < -1% (n20) |
|---|---|---|---|---|
| ATM / -3% | -1.83 (-2.28 / +0.44), ex-best -2.90 | +5.24 (+1.27 / +3.97), ex-best +2.63 | +10.87 | +18.95 |
| -1% / -4% | -4.71 (-3.45 / -1.26) | -1.07 (-2.74 / +1.67) | -0.19 | +6.30 |

- AM does hedge the overnight gap: corr(AM payoff, QQQ overnight loss) +0.72 vs PM +0.20. PM tracks the full Friday (+0.87).
- AM cost median 0.244% of spot vs PM 0.344% (ATM/-3%): the AM spread is cheaper because it carries one less day of risk.
- Both medians are negative (-0.15 / -0.17 per month); every positive sum is tail-driven. PM ATM/-3% top 4 Fridays
  (2020-03-20, 2026-11-20, 2025-02-21, 2022-01-21: all intraday Friday selloffs, SOQ near flat) = +7.6, ex-top-4 about -2.4.
- PM - AM sum +7.07 comes from full-Friday selloffs (+14.73); on overnight-gap days AM wins (-5.38 for PM - AM).

## Verdict: refuted as an edge
AM-settled SPX is the right instrument if the risk to cover is only the Thursday-night gap, and it is cheaper than PM,
but it loses money net (ex-best -2.90 ATM/-3%; -4.71 for the OTM spread) and the -1/-4% AM spread barely pays even on
gap days. Neither is free protection; any "PM wins" reading is 4 Fridays. No change to the stack.
Caveat: SOQ is a proxy (SPY open), not the actual SET print.
