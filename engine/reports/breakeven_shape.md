# List 12 #41: near-term inflation expectations jump, long-term barely move → IEF vs TLT spreads

Script: `engine/experiments/rates_credit_l12.py breakeven_shape`; output `breakeven_shape.txt`.

## Test
- FRED times out from the stack, so breakevens come from the Treasury par curves (home.treasury.gov): 5y breakeven = 5y nominal − 5y real; 5y5y forward = 2 × 10y breakeven − 5y breakeven (the FRED T5YIE / T5YIFR construction).
- Signal: 5y breakeven 5-session change in the top tenth of the past 2 years (past only) while the 5y5y forward moved ≤ 3bp. Non-overlapping, ≥ 10 sessions apart.
- Control: plain 10y yield 5-session rise in its top tenth.
- Outcomes: IEF and TLT 10 sessions later; TLT minus IEF (which put spread would have paid more). IS 2004-2016, OOS 2017+.

## Result (% per event, 10 sessions)
| group | half | n | IEF median | TLT median | TLT−IEF median (win) | TLT−IEF sum without top 10% |
|---|---|---|---|---|---|---|
| signal | IS | 36 | +0.15 | +0.19 | −0.11 (47%) | −13.9 |
| signal | OOS | 35 | +0.14 | −0.82 | −0.10 (46%) | −13.8 |
| 10y rate-rise control | IS | 106 | +0.09 | +0.00 | −0.03 (48%) | −23.0 |
| 10y rate-rise control | OOS | 91 | +0.03 | +0.01 | +0.09 (51%) | −25.5 |
| all sessions | IS | 328 | +0.03 | +0.09 | +0.02 (50%) | −82.8 |
| all sessions | OOS | 249 | −0.03 | −0.21 | −0.18 (45%) | −95.0 |

## Verdict
**Refuted.** After the signal IEF does not fall (median +0.15 / +0.14, i.e. IEF puts lose), and TLT−IEF is about −0.1 in both halves, close to the all-sessions base. The plain 10y rate-rise control behaves the same. The breakeven shape adds nothing over the rate move itself.

## Would unblock
Nothing; data was sufficient. Option prices not used since the share-level move is absent.
