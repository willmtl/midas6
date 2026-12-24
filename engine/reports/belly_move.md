# List 12 #46: intermediate-curve (belly) moves → IEF

Script: `engine/experiments/rates_credit_l12.py belly_move`; output `belly_move.txt`.

## Test
- Belly = 7y − (2y + 30y)/2 from the Treasury par curves. Signal: its 5-session change in the top or bottom tenth of the past 2 years (past only), non-overlapping ≥ 10 sessions.
- Control: plain 10y yield 5-session change in its top / bottom tenth.
- Outcome: IEF 10 sessions later. IS 2004-2016, OOS 2017+.

## Result (IEF 10d, %)
| group | half | n | median | win | sum without top 10% |
|---|---|---|---|---|---|
| belly yield up | IS | 83 | +0.21 | 57% | −2.2 |
| belly yield up | OOS | 84 | −0.00 | 49% | −24.3 |
| belly yield down | IS | 94 | +0.03 | 53% | −14.9 |
| belly yield down | OOS | 88 | −0.01 | 48% | −17.8 |
| 10y up | IS / OOS | 106 / 91 | +0.09 / +0.03 | 55% / 53% | |
| 10y down | IS / OOS | 106 / 82 | +0.15 / −0.06 | 56% / 46% | |
| all sessions | IS / OOS | 328 / 249 | +0.03 / −0.03 | 51% / 48% | |

## Verdict
**Refuted.** Neither belly direction predicts IEF in OOS (medians ~0), and the IS "belly up" bounce is carried by a few big wins (−2.2 without the top 10%). No better than the 10y signal, which is itself flat.

## Would unblock
Nothing; data sufficient.
