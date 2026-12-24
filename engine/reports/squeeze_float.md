# Short interest as a share of free float: no better detection, entries refuted

**Verdict: refuted.** Dividing short interest by an estimated free float, instead of shares outstanding, does not sharpen squeeze
detection: on its own it is noisier (SI / float >= 50%: precision 1.5% IS, 2.7% OOS, against 2.6% / 3.1% for SI / shares >= 50%).
Inside the top-0.5% squeeze alarm it helps IS (10.6% vs 7.5%) but not OOS (6.8% vs 6.6%). Buying high SI / float names at the new
entry times of log 196 loses: 0% of configurations have a positive median IS, 10% OOS, none both.

Script: `engine/experiments/squeeze_float.py` (reuses `squeeze_entry3`). Output: `squeeze_float.txt`. New data: SEC
`dei:EntityPublicFloat` per company in `engine/.cache/edgar/dei_float/`.

## Setup
- Float fraction per company = 10-K cover public float (USD, non-affiliate value at the Q2 end) / (unadjusted close x dei shares
  outstanding at that date), clipped to [0.02, 1], usable from the filing date, ffilled ~15 months. SI / float = SI / shares / fraction.
- Coverage: 2,183 of 2,632 names with short interest, 67% of eligible name-days.
- (a) Precision = share of name-days followed by a squeeze (log 187 label: +50% within 10 sessions) in the next 10 sessions.
- (b) Long entries as log 196 (first day, early +15/25% in 3 sessions, second leg), universes SI / float >= 50% and >= 100%,
  stop -15/-25%, target none/+30/+60%, time 5/10/20; 0.2% round trip.

## Results
| flag | IS precision (n) | OOS precision (n) |
|---|---|---|
| all covered | 0.3% (1,062,147) | 0.4% (990,363) |
| SI / shares >= 15% | 3.1% (37,855) | 3.1% (60,791) |
| SI / shares >= 50% | 2.6% (5,102) | 3.1% (3,465) |
| SI / float >= 50% | 1.5% (11,546) | 2.7% (11,197) |
| SI / float >= 100% | 1.0% (7,762) | 2.5% (5,909) |
| top-0.5% alarm | 7.5% (2,073) | 6.6% (3,341) |
| top-0.5% alarm & SI / float >= 50% | 10.6% (498) | 6.8% (1,212) |
| top-2% alarm | 6.1% (7,766) | 5.4% (10,811) |
| top-2% alarm & SI / float >= 50% | 7.6% (1,196) | 6.1% (2,488) |

Entries (IS-best per entry time): first day, SI / float >= 50%: IS median -0.7% (n76), OOS +0.2% (n84), win ~50%: nothing.
Early +25%: IS -2.4% (n56), OOS -6.7% (n97).

## Limits
- The float fraction is crude: median 0.97, so the clip at 1 binds often (price and share-count dates differ from the Q2 end;
  splits between them). Insider and institutional lock-ups beyond "affiliates" are not removed. A point-in-time vendor float
  history would be cleaner; we have none.
- 10-K cover values are annual; floats dated before 2019-08 have no price and are missing (thin early 2020).
