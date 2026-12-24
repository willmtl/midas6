# Option-implied odds of the +20% target at session 10 as a hold/exit rule: refuted (2026-12-24)

Script: `engine/experiments/swing_wheel/swing_options_l12.py 13`. Output: `swing_options_l12.txt`.
List 12 idea 13.

## Setup
- Trades: the 102 pullback10 4% day swings; 86 were still open at session 10 and had quotes.
- Implied odds: price of a call spread around the target strike (entry open × 1.20) divided by its width, from mid quotes at session 10. This approximates the risk-neutral probability of finishing above the target.
- Compared with the current return at session 10 as a predictor of the rest-of-trade return.
- Rule tested: exit the bottom third of trades.

## Results
| | spearman vs odds | spearman vs current return | exit bottom third by odds: exited / kept rest med | by current return: exited / kept |
|---|---|---|---|---|
| IS n 63 | +0.05 | -0.16 | +1.89% / +5.66% | +7.25% / +3.42% |
| OOS n 23 | +0.17 | +0.15 | +4.74% / +8.85% | +2.39% / +8.79% |

## Verdict
The implied odds rank trades in the right direction in both halves, unlike the current return, which flips sign. But the trades it would exit still earn a positive rest-of-trade median (+1.9% IS, +4.7% OOS), so cutting them loses money. Refuted as an exit rule. It could at most serve as a sizing tilt, and the correlation (+0.05 / +0.17) is too weak for that.

## Caveats
- The ratio is only a crude probability: the call spread strikes are discrete and EOD mids are noisy on small names.
