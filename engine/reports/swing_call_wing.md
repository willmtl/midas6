# Shares vs ATM call vs ATM/+20% call spread on 4% day swings: premium beyond the target does not pay (2026-12-24)

Script: `engine/experiments/swing_wheel/swing_options_l12.py 16`. Output: `swing_options_l12.txt`.
List 12 idea 16. Earlier: `swing_calls.md`.

## Setup
- Trades: the 102 pullback10 4% day swings, with option exits at the swing exit (target, 21 sessions, or at intrinsic if expired).
- Contracts: first expiry 25-45 days out, bought at the ask and sold at the bid (EOD).
- Wing: the +20% call held alone, which is the part of an ATM call that the spread sells away.

## Results (options per $ of premium, shares per $ of position)
| | IS mean / med / worst / best | OOS mean / med / best |
|---|---|---|
| shares | 11.09 / 15.08 / -28.27 / 26.35 | 13.10 / 17.66 / 22.87 |
| ATM call | 48.23 / 42.27 / -100 / 611 | 95.92 / 116.88 / 287 |
| ATM / +20% call spread | 34.16 / 21.95 / -101 / 500 | 93.94 / 129.04 / 235 |
| +20% wing alone | 13.19 / -99.24 / -100 / 1990 | 17.25 / -100 / 1136 |

- Wing P&L per $ of position: IS mean -0.38% / median -0.34%; OOS -0.02% / -0.63%.

## Verdict
The upside beyond the target has not earned its premium. The trade exits at +20%, so the wing pays only on a handful of gap-throughs: its median is -100% and its mean is driven by one or two trades. The ATM call's higher IS mean comes from the same outliers, while its median is higher than the spread's only IS (42 vs 22) and lower OOS (117 vs 129). No change: the existing spread is the better structure when options are used, and shares remain the sleeve.

## Caveats
- EOD quotes. The mean is dominated by the best trade, so judge by median and tails.
