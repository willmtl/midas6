# FINRA % shorted on the buyback day trade, main strategy (2026-12-26)

Script `engine/experiments/swing_wheel/goal_short_buyback.py`, output `goal_short_buyback.txt`. % shorted = latest FINRA short interest
(published >= 8 business days before the trade day) x prior close / market cap. 665 events 2020-03..2026-09 (sz >= 5%, mcap >= 1B),
% shorted known 100%, quantiles 20/50/80 = 1.8 / 3.6 / 7.8%.

## Per trade (open to close - 10 bp)
| % shorted | n | median | ex-top-5% | win | IS / OOS |
|---|---|---|---|---|---|
| all | 665 | +0.99% | +0.74% | 63% | +1.45 / +0.35 |
| < 2% | 162 | +0.77% | +0.63% | 62% | +1.12 / +0.07 |
| 2-5% | 269 | +1.00% | +0.79% | 63% | +1.78 / +0.28 |
| 5-7.6% | 96 | +1.15% | +0.88% | 62% | +1.77 / +0.51 |
| >= 7.6% | 138 | +1.06% | +0.88% | 64% | +1.25 / +0.95 |

Mild monotone tilt: heavily shorted names do a bit better (OOS +0.95 vs +0.07), opposite of the 20-session "avoid" signal.

## Main strategy (refit; check row = all events, Sharpe 2.92, OOS 2.68)
Skip >= 7.6% (avoid filter) 2.88 / 2.58 (hurts); skip < 2% 2.92 / 2.67 (CAGR 65.5 vs 63.7); only >= median 2.89 / 2.60;
x1.5 when >= 5% 2.92 / 2.68 (DD -13.0 vs -11.6); x0.5 when < 2% 2.91 / 2.66.

## Verdict
Do not apply the "heavily shorted = avoid" filter to buyback: it costs. Tilt toward shorted names is real per trade but adds nothing
to the main strategy Sharpe. Keep buyback as is.
