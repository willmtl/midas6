# Put spread over only the first two nights of a 4% day swing vs over the whole swing: refuted (2026-12-24)

Script: `engine/experiments/swing_wheel/swing_options_l12.py 11`. Output: `swing_options_l12.txt`.
List 12 idea 11. Related: `swing_calls.md`.

## Setup
- Trades: 4% day pullback10 swing (+20% target / 21 sessions / no stop), 2020-03+, with an EOD chain and a split guard: 102 trades (IS 2020-03..2023 n 77, OOS 2024+ n 25).
- Hedge: buy the put nearest spot at the ask, sell the put nearest 0.90 × spot at the bid, first expiry 25-45 days out, one spread per share on entry day.
- Two-night version: unwind (long at the bid, short at the ask) after two sessions. Whole-swing version: unwind at the trade exit.
- EOD chain quotes (no 15:50 chains for most swing names). Shares pay 0.1% per side.

## Results (P&L % of position)
| | IS mean / med / q05 / worst | OOS mean / med / q05 / worst |
|---|---|---|
| shares | 11.26 / 15.09 / -11.34 / -28.27 | 13.10 / 17.66 / -5.54 / -12.24 |
| + put spread 2 nights | 8.08 / 10.26 / -11.13 / -28.04 | 11.47 / 13.90 / -7.78 / -12.51 |
| + put spread whole swing | 7.37 / 9.27 / -8.58 / -23.64 | 10.11 / 12.23 / -3.52 / -6.85 |

- When are losses? 39 trades fell more than 5% intratrade. Their trough session has quartiles 2.5 / 4 / 8.5, and only 26% bottom within the first 2 sessions.
- Worst 2-night move: IS -15.8%, OOS -5.2%. Worst intratrade move: IS -28.6%, OOS -13.4%.
- Premium paid: 4.8% (IS) / 3.9% (OOS) of position. Net cost: 3.2% / 1.6% for two nights, 3.9% / 3.0% for the whole swing.

## Verdict
Refuted. The losses are not concentrated in the first two nights, so the two-night hedge costs 3 pts of mean and leaves the tail untouched (IS worst -28.0 vs -28.3). The whole-swing hedge does trim the tail (OOS worst -6.9 vs -12.2), but it costs 3-4 pts of median in both halves. Keep the sleeve unhedged.

## Caveats
- EOD bid/ask is wider than 15:50 quotes, which overstates hedge cost by perhaps 1 pt.
- OOS n 25.
