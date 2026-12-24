# Half-period call spread renewed once vs one full-period spread on 4% day swings: refuted (2026-12-24)

Script: `engine/experiments/swing_wheel/swing_options_l12.py 19`. Output: `swing_options_l12.txt`.
List 12 idea 19.

## Setup
- Trades: the 102 pullback10 4% day swings.
- Full: one ATM / +20% call spread, first expiry 28-45 days out, held to the swing exit.
- Half: the same strikes with a 10-18 day expiry. At session 10, if the trade is still open and below target, close it and buy a new ATM / +20% spread (strikes reset to the current price), held to the exit. The renewal fired 86 times.
- Ask/bid fills, EOD quotes. P&L is per $ of position, using one spread per share.

## Results
| | IS mean / med / q05 / worst | OOS mean / med / q05 / worst |
|---|---|---|
| one full-period spread | 1.70 / 1.73 / -6.99 / -11.41 | 5.73 / 7.69 / -4.29 / -5.10 |
| half-period + renewal | 2.07 / 2.79 / -9.12 / -14.42 | 5.34 / 6.56 / -5.69 / -7.51 |

- Premium as % of position: full 6.87% vs half + renewal 8.93% (IS); 5.86% vs 7.31% (OOS).
- Late recoveries (target hit after session 10, n 20 IS / 9 OOS): capture full +6.26% vs half +4.82% (IS); +9.31% vs +9.42% (OOS).

## Verdict
Refuted. The renewal pays a second spread of bid/ask, has a worse tail in both halves, and gives no better capture of the late recoveries. The IS median edge (+1 pt) reverses OOS (-1.1 pt). Keep one full-period spread if options are used at all.

## Caveats
- EOD quotes. Renewal only at session 10; other renewal days were not tried.
