# Earnings inside an open 4% day swing: hold shares vs put spread vs close and re-enter: holding wins, alternatives refuted (2026-12-24)

Script: `engine/experiments/swing_wheel/swing_options_l12.py 12`. Output: `swing_options_l12.txt`.
List 12 idea 12.

## Setup
- Trades: the same 102 pullback10 4% day swings as `swing_two_night_puts.md`. Of these, 26 had an earnings report while the trade was open (`earnings/<T>_eps_*`, using AfterMarket / BeforeMarket timing).
- Hedge: put spread ATM / 0.92 × spot bought at the close before the report and unwound at the close after it (ask/bid, EOD chains).
- Re-enter: sell shares at the close before the report, buy back at the close after it (0.1% per side), then follow the original exit.

## Results (trade P&L % of position)
| | IS n 16 mean / med / worst | OOS n 10 mean / med / worst |
|---|---|---|
| hold shares | 9.61 / 11.77 / -12.51 | 17.77 / 19.80 / 3.44 |
| hold + put spread | 8.75 / 11.15 / -11.52 | 15.79 / 17.56 / 0.53 |
| close, re-enter | 8.08 / 9.80 / -9.78 | 15.52 / 17.52 / 1.52 |

- Report gap (close before to close after): mean +1.54%, median +0.86%, worst -9.34%, best +18.99%. On swing names the report skews positive.
- Put spread premium: 2.7% of position.

## Verdict
Holding through the report is best in both halves. The put spread costs about 1-2 pts of mean and only trims the IS worst by 1 pt. Closing and re-entering gives up the positive report drift. Refuted as rules; keep holding.

## Caveats
- n 26 total. Uses EOD quotes, so the put spread looks more expensive than it would at 15:50.
