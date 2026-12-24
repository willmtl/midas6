# USO futures roll window (List 6 #9)

Script: `engine/experiments/uso_roll_window.py`, output `engine/reports/uso_roll_window.txt`.

## Question
Do the WTI maturities USO rolls move unusually during its monthly transfer and reverse afterwards, and can USO options capture it?

## What was tested
No WTI futures curve is on disk (ThetaData key = options only; no CME data), so the test is at ETF level with a tradable pair:
USO (front-heavy) minus USL (12-month strip), daily adjusted return, in bp. Roll = USO's 4 prospectus roll sessions
(approximated as 10..7 sessions before the front contract's last trade, ~3 sessions before the 25th); after = the next 5 sessions.
USO changed its rule in April 2020 (holdings spread across months), so 2008-2020-03 is the mechanism check and 2020-04+ the tradable period.

## Result (bp/day, USO - USL)
| period | roll mean / median (t) | after mean / median | other mean |
|---|---|---|---|
| 2008-2020-03 (old rule) | -8.5 / -6.6 (t -2.8) | -1.0 / +2.1 | -3.6 |
| 2020-05..2023 IS (ex Apr 2020) | -0.6 / -3.4 (t -0.2) | +2.6 / +3.1 | +0.9 |
| 2024+ OOS | -7.2 / -2.2 (t -0.7) | +10.6 / +6.3 | +7.5 |

- Old rule: USO underperformed its strip by ~5 bp/day more during the roll than otherwise (the known front-run drag). That result survives dropping the top 2% of days. The after window did not reverse it: the median was +2 bp and the month-level correlation between the roll sum and the after sum was +0.25, not negative.
- From April 2020 on, the roll-window effect is gone. In IS (ex April 2020) it is not significant. April 2020 alone produced the -9 bp IS mean, which becomes +2 bp when the top 2% of days are dropped. In OOS the median is -2 bp with t -0.7. No reversal pattern is stable: in IS (ex April 2020), after following a negative roll had a median of +2 bp; in OOS it had a median of -9 bp.
- The edge is at most a few bp per day over 4 days, around 10-30 bp per month on the spread. USO options have a bid/ask of about 1-3% of premium, plus the USL leg. Options cannot capture this.

## Verdict
REFUTED for the current USO. The roll effect was real under the pre-2020 rule and gone after the April 2020 rule change, with no reversal to trade. Options were not priced because the underlying effect fails IS and OOS.
Unblock for a futures-level version: a daily CL1..CL12 settlement history (CME DataMine or Nasdaq Data Link CHRIS, paid) plus USO's daily holdings file.
