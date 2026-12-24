# List 12 #48: primary-dealer Treasury inventory + financing stress → TLT puts

Script: `engine/experiments/rates_credit_l12.py dealer_inventory`; output `dealer_inventory.txt`.

## Test
- NY Fed primary dealer statistics API: net coupon Treasury positions > 7y (PDPOSGSC-G7L11 + G11, or G11L21 + G21 from 2022), weekly from 2013-04. 715 releases.
- Signal week = release date (as-of + 9 days, next trading day). Signal: inventory 4-week change in the top fifth of the past 104 weeks AND SOFR − EFFR 20-day change > 0 (repo financing tighter; NY Fed rate API). 46 signal weeks.
- Control: TLT 4-week trend down alone; inventory alone.
- Outcome: TLT 5 and 20 sessions later. IS before 2022, OOS 2022+.

## Result (TLT %)
| group | half | n | 20d median | 20d win | 20d sum without top 10% |
|---|---|---|---|---|---|
| inventory up + financing tighter | IS | 14 | +0.96 | 57% | +10.0 |
| inventory up + financing tighter | OOS | 27 | −1.57 | 44% | −33.8 |
| inventory up alone | IS / OOS | 72 / 59 | +0.41 / −1.35 | 56% / 46% | |
| TLT trend down alone | IS / OOS | 192 / 136 | +0.34 / −0.77 | 53% / 39% | |
| both + trend down | IS / OOS | 5 / 9 | −1.76 / +1.36 | 40% / 89% | |
| all weeks | IS / OOS | 382 / 211 | +0.16 / −1.29 | 52% / 39% | |

## Verdict
**Refuted.** The OOS drop (−1.57) is just the 2022+ bear market (all weeks −1.29); IS has the opposite sign (+0.96). Adding the trend filter flips again (OOS +1.36, n 9). No edge for TLT puts beyond base drift.

## Would unblock
Nothing; data sufficient (weekly granularity is the limit).
