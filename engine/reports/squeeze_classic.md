# Stock selection: stacked classic squeeze conditions: refuted

**Verdict: refuted.** Stacking the textbook conditions (SI / free float >= 30%, IBorrowDesk fee >= 50%, < 100k shares available,
optionally the alarm) picks squeezes no better than the alarm score alone, and long entries on those pools lose: 558 configurations
with IS n >= 30, 3% positive median IS, 1% OOS, none in both halves.

Script: `engine/experiments/squeeze_classic.py` (reuses `squeeze_float.float_frac`, `squeeze_fade.borrow`, `squeeze_entry3`).
Output: `squeeze_classic.txt`. Raised by the user: "it's likely stock selection".

## Setup
- Pools per name-day, all known before the day; close >= $1 (no $3 floor), 20-session dollar volume >= $1M, no recent split.
- (a) precision for the log 187 label (+50% within 10 sessions). The label exists only for high-SI names >= $3, so below $3 it is
  a lower bound. (b) log 196 entries (first day, early +15/25%, second leg; stop -15/-25%, target none/+30/+60%, 5/10/20 sessions;
  0.2% round trip), fit by IS median, judged OOS. The entries do not depend on the label.
- Not stacked: float size (no point-in-time float share count), retail attention.

## Results
| pool | precision IS / OOS | name-days per month |
|---|---|---|
| old alarm top 0.5% | 7.6% / 6.7% | 91 |
| old alarm top 2% | 6.2% / 5.6% | 316 |
| SI / float >= 30% | 2.4% / 2.8% | 563 |
| fee >= 50% | 0.7% / 1.5% | 297 |
| < 100k available | 0.8% / 0.7% | 2,260 |
| SI/float 30% + fee 50% | 5.0% / 1.0% | 16 |
| SI/float 30% + < 100k | 4.0% / 2.9% | 53 |
| SI/float 30% + fee 50% + < 100k | 4.7% / 1.2% | 9 |
| SI/float 50% + fee 100% + < 100k | 0.7% / 2.2% | 3 |
| alarm 2% + fee 50% | 7.0% / 6.3% | 14 |
| alarm 2% + SI/float 30% + fee 50% | 5.6% / 3.2% | 4 |

- No stack beats the alarm; the all-three pool is 4.7% IS but 1.2% OOS. Extreme fee / no availability mostly marks names that just
  keep falling (shorts are right), not squeezes.
- Entries, IS-best per pool: SI/float 30% + fee 50% + < 100k, early +15%: IS median +5.0% (n36), OOS -14.5% (n42); alarm 2% +
  fee 50%, early +25%: IS +3.3% (n43), OOS -12.3% (n30); first-day entries about -8% to +0.2% in both halves. The few IS-positive
  medians sit on n 35-45 and flip OOS.
