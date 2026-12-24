# Perfecting the buyback cash top-5 + low volatility + large cap quarterly book (and the share-count shrinker variant)

Script: `backend/buyback_book_perfect.py` (needs `backend/_bb/`: panel rebuilt with `START=2009 python buyback_backtest.py`,
100,614 rows, 69 quarters 2009-06-30..2026-06-30, median 1,572 names per quarter). Run date 2026-12-24.

## Setup
- Point in time: SEC XBRL frames. Formed at the month end 3 months after quarter end, held 3 months (monthly marks, buy and hold
  inside the quarter). Universe: market cap >= $300M, price >= $5. Low volatility = std of the last 12 monthly returns at formation
  (only price data up to the formation date). Large = log market cap.
- Cost: 10 bp per side on actual turnover (not the flat 0.2%/quarter of `buyback_combo.py`).
- Survivorship: dead tickers are matched by exact normalized name only; unmatched dead names drop out of the panel (bias up).
  Names that stop pricing mid-quarter are sold at the last price (base), -30% or -100% (sensitivity below).
- Windows: in-sample 2010-2023 (the old rule was picked on 2021-23 only, so 2010-20 is never-fitted history for it),
  out-of-sample 2024+ (11 quarters, untouched).
- Grid: 5 bases (buyback cash top quintile, buyback cash top 2 quintiles, shares shrink < -2%, shares shrink < -4%,
  remaining authorization top quintile) x volatility cut (none / low half / low third) x size cut (none / large half / large third)
  x weighting (equal / inverse volatility) = **90 variants**, plus 18 control rows (same cuts, all stocks, no buyback condition).
  Picked on in-sample 2010-23 Sharpe (monthly).

## Results (CAGR % / Sharpe / maxDD %, monthly; xs = CAGR minus SPY)
| book | 2010-20 | 2021-23 | in-sample 2010-23 | out-of-sample 2024+ |
|---|---|---|---|---|
| SPY | 13.7 / 0.99 / -19.4 | 9.9 / 0.63 / -23.9 | - | 15.3 / 1.24 / -7.8 |
| **in-sample pick: shares shrink < -2%, low vol half, large third, equal weight** (51 names) | xs +1.6 | 13.7 / 0.87 / -14.9 | 15.1 / 1.06 / -24.0 | 16.0 / 1.28 / -8.5 (xs -3.5) |
| same, inverse-vol weight (literal top cell) | 15.4 / 1.13 / -23.5 | 13.3 / 0.86 / -14.5 | 14.9 / 1.06 / -23.5 | 15.8 / 1.26 / -8.0 (xs -3.7) |
| old rule: buyback cash top quintile, low vol half, large half, equal (53 names) | 13.1 / 0.91 / -29.4 (xs -0.4) | 15.8 / 0.89 / -15.9 | 13.7 / 0.90 / -29.4 | 18.1 / 1.31 / -9.9 (xs -1.5) |
| control: all stocks, low vol third, large third, equal (167 names) | 14.8 / 1.22 / -21.1 | 7.2 / 0.51 / -18.6 | 13.1 / 1.02 / -21.1 | 10.7 / 0.98 / -6.5 |
| control: all stocks, no cuts | 15.7 / 0.91 | 6.0 / 0.40 | 13.7 / 0.79 / -30.5 | 13.1 / 0.89 / -15.6 |

- Plateau: the top 4 in-sample cells are all shrinkers + low vol half + large third (both weightings, -2% and -4%):
  in-sample 1.02-1.06, out-of-sample 1.26-1.29. Buyback cash cells sit at 0.94-0.98. A plateau, not a peak.
- The old rule did **not** beat SPY in never-fitted 2010-20 (13.1% vs 13.7%, Sharpe 0.91 vs 0.99).
- Delisting haircut: pick out-of-sample 16.0 -> 15.5 (-30%) -> 14.8 / 1.16 (-100%); in-sample unchanged (no mid-quarter deaths in
  the panel because dead names mostly dropped out, see survivorship).

## Tails (never judge by the mean)
| book | quarters | median quarter | win | worst / best | Sharpe without best 2 quarters |
|---|---|---|---|---|---|
| pick, in-sample | 55 | +3.6% | 75% | -23.5% / +16.9% | 1.06 -> 0.96 |
| pick, out-of-sample | 11 | +1.7% | 91% | -0.0% / +10.3% | 1.91 -> 1.71 |
| old rule, in-sample | 55 | +4.2% | 73% | -29.4% / +20.7% | 0.88 -> 0.78 |

Name-quarter tails (quarterly Sharpe): pick in-sample 1.13, without top 5 name-quarters 1.12, **without top 10% 0.65**
(SPY 0.99 on the same quarters); out-of-sample 1.92 / 1.63 / **0.29** (SPY 1.41). Median quarterly excess vs SPY: +0.37% in-sample,
**-2.00% out-of-sample**. Old rule: in-sample 0.94 / 0.92 / 0.46, out-of-sample 1.84 / 1.61 / 0.08. Like any long-only stock book,
the return is the top decile of names.

## Placebo (500 random same-count draws from the same low-vol/large pool)
- Pick: in-sample real 1.13 vs random median 0.96 / 95th 1.06, p 0.002; out-of-sample 1.92 vs 1.24 / 1.66, p 0.008.
- Old rule: in-sample 0.94 vs 0.88 / 0.98, p 0.16 (fails); out-of-sample 1.84 vs 1.11 / 1.60, p 0.004.
So share-count shrink beats random low-vol large-cap names in both windows; buyback cash only out of sample.

## Stack sleeve (replace k of the live stack "A+3D take 4x, wait", monthly; stack alone 41.7 / 2.42 / -6.1, in-sample 2.71, out-of-sample 2.14)
Correlation with the stack 0.06.
| k | all | in-sample (to 2023) | out-of-sample 2024+ |
|---|---|---|---|
| 0.1 | 39.8 / 2.51 / -5.6 | 2.82 | 39.9 / 2.20 / -5.6 |
| 0.2 | 37.6 / 2.60 / -5.1 | 2.89 | 37.2 / 2.29 / -5.1 |
| 0.3 | 35.4 / 2.65 / -4.6 | 2.88 | 34.5 / 2.37 / -4.6 |
Old rule at k 0.2: 38.2 / 2.62 / -5.6, out-of-sample 2.28. Sharpe and drawdown improve, CAGR falls ~2 pts per 0.1 of weight.
Not checked: whether a plain SPY or low-vol ETF sleeve gives the same gain (likely most of it; SPY correlation with the stack
was not computed here).

## Verdict: keep as lead (not adopted)
Exact best rule: each quarter-end + 3 months, take stocks with market cap >= $300M and price >= $5 whose diluted shares fell more than
2% year over year (SEC XBRL), keep the lower half by 12-month monthly-return volatility, then the largest third by market cap
(~51 names), equal weight, hold 3 months.
Why not adopt: it does not beat SPY out of sample (-3.5%/yr, median quarter -2.0% vs SPY), without the top 10% of name-quarters the
Sharpe collapses (0.29 out-of-sample), and the stack gain is a generic low-correlation equity sleeve that trades CAGR for Sharpe.
What would move it: compare against a SPY / USMV sleeve at the same k; fix survivorship (CRSP-style dead-name returns).
