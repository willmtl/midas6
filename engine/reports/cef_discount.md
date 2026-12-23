# Closed-end fund discount reversion — REFUTED (tail-driven, OOS negative)

Script: `engine/experiments/swing_wheel/cef_discount.py`. NAVs from EODHD `X<ticker>X.US` (in our plan, no purchase).
81 liquid CEFs with price + NAV, 2015-01 to 2026-12 (today's survivors: survivorship bias, mild since CEFs mostly merge).
z = discount vs its own 252-day mean/std, lagged a day; Friday rebalance; 20 bp/side; borrow 2%/yr; excess over bills.

| stream | ex Sharpe all | 2016-19 | IS 2020-23 | OOS 2024+ | vol | corr to stack | best 3 months share | 2020-03 month |
|---|---|---|---|---|---|---|---|---|
| L/S quintile | 0.57 | -0.44 | 1.91 | -0.22 | 7.7% | 0.11 | 70% | +21.9% |
| long cheap quintile (no hedge) | 0.53 | 0.87 | 0.49 | 0.45 | 15.6% | — | 44% | -8.4% |
| L/S z<-1 vs z>1 | 0.49 | -0.25 | 1.67 | -0.77 | 11.5% | 0.05 | 82% | +25.0% |

Stack blends, ex Sharpe all / IS / OOS (raw all; CAGR; maxDD). Stack: 2.18 / 2.41 / 1.91 (raw 2.36).

| | 0.5x | 1x | 2x |
|---|---|---|---|
| L/S quintile | 2.33 / 2.74 / 1.82 (2.50; 51.4%; -10.9%) | 2.37 / 2.88 / 1.68 (2.52; 58.0%; -11.7%) | 2.26 / 2.88 / 1.35 (2.38; 71.2%; -14.5%) |
| long cheap | 1.89 / 1.99 / 1.75 (2.03) | 1.58 / 1.60 / 1.57 (1.68) | 1.20 / 1.20 / 1.28 (1.27) |
| z +-1 | 2.30 / 2.86 / 1.60 (2.47) | 2.20 / 2.89 / 1.25 (2.35) | 1.88 / 2.64 / 0.65 (1.97) |

Verdict: the L/S all-period gain (2.33-2.37 vs 2.18) is the March-2020 discount blowout snapping back (one month = most of the
excess); 2016-19 and 2024+ are negative and every blend lowers OOS Sharpe. Not a Sharpe-4 stream.
