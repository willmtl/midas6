# A different squeeze definition (covering / holding runs): refuted

**Verdict: refuted.** Retraining the squeeze alarm on stricter labels (the shorts actually covered, or the run lasted) does not
detect squeezes better than the old alarm, and long entries on the new alarms lose like before: 162 configurations each, 0 with a
positive median in both halves (cover: 3% IS, 2% OOS; hold: 3% IS, 0% OOS).

Script: `engine/experiments/squeeze_cover.py` (reuses `short_squeeze_warn` features/fit and `squeeze_entry3` entries). Output: `squeeze_cover.txt`.

## Setup
- Old label (logs 187-198): a +50% run off the 10-session low on a high-SI name (C >= $3, SI >= 15% or days to cover >= 5); 1,555 runs.
- cover: short interest / shares at 25 sessions after the cross <= 80% of the value before the run (published SI, 8-session lag).
  311 of the 1,283 runs with SI on both sides: most "squeezes" are not covering.
- hold: close 10 sessions after the cross >= 1.3x the base; 1,283 runs (83%; the match with the SI count is coincidence, rechecked).
- Per label: refit the logistic score (same 14 features, IS 2020-23), IS top-0.5% / top-2% cuts; then log 196 entries (first day,
  early +15/25%, second leg; stop -15/-25%, target none/+30/+60%, 5/10/20 sessions; 0.2% round trip).

## Results
Precision for a squeeze in the next 10 sessions (IS | OOS):
| alarm | old label | cover label | hold label |
|---|---|---|---|
| old top-0.5% | 7.9% / 7.2% | 1.6% / 0.9% | 5.8% / 5.2% |
| cover top-0.5% | 7.8% / 7.8% | 1.4% / 1.0% | 5.7% / 5.7% |
| hold top-0.5% | 8.0% / 7.1% | 1.8% / 1.0% | 6.1% / 5.2% |
Top-2% alarms are similar. Covering is not predictable from these features (the cover alarm is no better at it than the old one).

Entries, IS-best: early +15% on the cover top-0.5% alarm, stop -25%, target +30%, 20 sessions: IS median +2.7% (n389), OOS -4.9%
(n311), ex-GME/AMC/BBBY -5.0%. Hold top-2% early +25%: IS +3.0%, OOS -8.0%. First-day and second-leg entries: about -1% to +0.5%
in both halves, win 45-51%. Same pattern as logs 196-198: IS medians up to +3% revert to negative OOS.

## Limits
- Short interest is twice a month with a lag, so "cover" is measured coarsely; daily borrow utilisation would be sharper (not held).

## Daily covering label from IBorrowDesk (log 201)
- coverIB: IBorrowDesk shares available 10 sessions after the cross >= 2x the run's base day (shares returned to lenders, daily
  instead of the twice-monthly SI). 317 of the 1,321 runs with availability on both days.
- Detection: the coverIB top-0.5% alarm hits the coverIB label 1.7% IS / 1.1% OOS, against 1.5% / 0.9% for the old alarm; no gain.
- Entries: 0 of 162 configs positive in both halves (1% IS, 1% OOS); IS-best top-2% early +25%: IS +1.6%, OOS -8.3%.
- IBorrowDesk has fee and shares available only, no utilisation; fee and availability as alarm features were already refuted
  (squeeze_borrow.md, log 190).
