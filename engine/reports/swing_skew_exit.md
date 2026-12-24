# Downside skew jump as a swing exit vs a matched stock decline: refuted (2026-12-24)

Script: `engine/experiments/swing_wheel/swing_options_l12.py 14`. Output: `swing_options_l12.txt`.
List 12 idea 14.

## Setup
- Trades: the 102 pullback10 4% day swings, giving 1349 trade-days with a skew reading.
- Skew: implied vol of the 0.90 × spot put minus implied vol of the ATM put (EOD mid, first expiry 20-50 days out).
- Trigger: the 3-session skew change exceeds the IS 90th percentile (+4.3 vol pts) while the stock moved less than ±2% over those 3 sessions.
- Control: the stock's 3-session move falls in the IS worst decile.
- Outcome: rest-of-trade return after the trigger (first trigger per trade).

## Results (rest-of-trade return)
| | n | median | mean | q05 | share < 0 |
|---|---|---|---|---|---|
| IS skew jump, stock flat | 15 | +8.01% | +6.75% | -8.17% | 20% |
| IS stock drop control | 39 | +13.53% | +11.04% | -6.82% | 28% |
| IS all trade-days | | +3.58% | +4.10% | | |
| OOS skew jump, stock flat | 7 | +5.33% | +4.11% | -9.03% | 29% |
| OOS stock drop control | 11 | +22.25% | +16.95% | +0.56% | 9% |
| OOS all trade-days | | +7.32% | +8.23% | | |

## Verdict
Refuted. After a skew jump the rest of the trade is still positive (median +8.0 IS / +5.3 OOS), so exiting or reducing loses money. A stock drop inside the swing is a buy signal, not a sell signal: these setups mean-revert. Do not add an exit.

## Caveats
- The trigger is rare (n 15 / 7). Skew comes from EOD mids on mid-cap chains, which is noisy.
