# Flagship implementation audit · 2026-12-21

**Baseline findings at 1544725.** Treat forward returns as unverified until the scoring fixes and replay are complete. This review covered the flagship ledger, scorer and related scheduling code. No production ledger was available locally to quantify the impact. The historical engine already divides by total weight and applies pullback exposure.

## P0 — Reproduce and correct the forward score

### 1. Raw weights and exposure

The [ledger writer](../backend/survivorship_smallcap_study.py#L5127) saves relative weights and exposure separately. The [scorer](../backend/forward_score.py#L23) sums weighted returns without dividing by total weight or applying exposure. This can magnify gains and losses.

Local reproduction used two stocks with raw weights of 1 each. Both rose from 100 to 110. Uninvested cash earned zero.

| Exposure | Expected return | Observed return |
|---|---:|---:|
| 100% | 10% | 20% |
| 50% | 5% | 20% |

- [x] For a complete book with positive total weight, compute `exposure * sum(weight * return) / sum(weight)`. Define handling for cash-only books, invalid weights and incomplete marks.
  - 2026-12-22: verified in 6e6cd06 (`forward_score.score`); cash-only book scores 0, negative/non-finite weight or zero-weight invested book raises, missing invested weight nulls the compound. Replay of the 122-month trace: old scorer multiplied returns by the raw weight sum (mean 6.3, max 15), median month +19.5% vs +3.9% corrected, compounded total meaningless (equity went negative). See `engine/reports/flagship_audit_run.md`.
- [ ] Preserve the original ledger and previous scores. Recompute all available periods, compare old and corrected monthly and compounded returns, and flag periods with unresolved data.
  - BLOCKED 2026-12-22: no `forward_ledger.jsonl` or `forward_score.json` exists on this host (only `live_flagship_picks.json`, last written 2026-10-29), so there are no production periods to recompute. The backup-on-first-overwrite path is in place. A historical replay (trace books scored old vs new) stands in; see the run report.

### 2. Test coverage

The [existing test](../backend/test_forward_score.py) passed locally because its weights already sum to one and it never exercises half exposure.

- [x] Add the two cases above, unequal conviction weights, losses and a multi-month compounding check. Verify that scaling every raw weight by the same positive factor leaves performance unchanged.
  - 2026-12-22: 10/10 pass in container. Added the 4:1 at 0.5 exposure example (+3.5%) at three weight scales, and a TSX-holiday mark case.

## P1 — Check the evidence behind each return

### 3. Recording time

The [freeze step](../backend/survivorship_smallcap_study.py#L5121) can record a prior formation date. The scorer ignores `recorded_at`, so returns earned before recording can enter the forward record. The frequency of late records is unknown.

- [x] Retain formation, recording and first executable timestamps. Separate retrospective returns from forward results and align benchmark dates. Test a late freeze across a weekend.
  - 2026-12-22: rows carry date / recorded_at / entry; SPY uses the same sessions; Fri 27 Nov 19:00 UTC test enters Mon 30 Nov. Replay cost of the day-1 23:30 UTC freeze vs entry at formation: Sharpe 1.94 -> 1.78 full, 2.48 -> 2.29 OOS.

### 4. Stale prices and delistings

The [price query](../backend/forward_score.py#L41) accepts any earlier close without returning its date. A suspended or delisted holding can keep an old mark indefinitely. The [historical engine](../backend/survivorship_smallcap_study.py#L2148) recognizes total losses for some confirmed distressed delistings.

- [ ] Return quote dates, check freshness against trading sessions and reconcile confirmed corporate actions. Report unresolved marks separately. Test holidays, suspensions and confirmed delistings.
  - PARTLY DONE / BLOCKED 2026-12-22: exact-session marks only (stale closes rejected, unresolved names listed with missing_weight). Fixed: TSX names were marked on NYSE sessions, so Canada Day / Civic Holiday / 3 Jan 2022 left them unresolved (replay provisional months 5 -> 2 at formation timing, 10 -> 3 at the scheduled timing). Still blocked: no verified settlement source for confirmed corporate actions (e.g. MNDT cash takeout Sep 2022 stays unresolved), and TSX names score in CAD while the engine uses USD.

### 5. Missing observations

The [scorer](../backend/forward_score.py#L21) lists missing holdings but gives them zero contribution. A missing SPY return compounds as zero.

- [x] Show missing portfolio weight and benchmark coverage. Mark incomplete periods and affected cumulative comparisons as provisional. Test a missing position with positive weight and a missing benchmark.
  - 2026-12-22: verified; `missing_weight`, `provisional` and null `total` / `spy_total` are tested. Replay: 2/122 months stay provisional (MNDT 8.3%, TCNNF 12.5%), so the compounded total is null, as designed.

### 6. Portfolio drawdown

The [basket MAE calculation](../backend/survivorship_smallcap_study.py#L2344) averages individual worst excursions, which can occur on different dates. For two equal initial holdings with cumulative returns of −20% and +20% on day one and +20% and −20% on day two, the basket is flat at both closes while the average worst excursion is −20%. This finding is specific to `basket_mae`.

- [x] Build synchronized portfolio equity from daily marks. Measure loss from entry and peak-to-trough drawdown separately. Keep the example as a regression test.
  - 2026-12-22: `basket_risk` verified. Fixed two gaps: dropped (weight None) picks voided the month, and TSX holidays voided it (coverage 106 -> 119/122). Old basket_mae vs synchronized loss from entry: median -5.4% -> -2.1%, worst -28.5% -> -24.8%. Peak drawdown is reported separately: median -5.9%, worst -28.3%.

## P2 — Verify reconciliation and operations

### 7. Reconciliation

The [live comparison](../backend/survivorship_smallcap_study.py#L5102) checks ticker lists for the latest common month. Matching lists can hide different allocations.

- [x] Compare the exact frozen month, conviction weights, exposure and effective allocations. Test identical tickers with different weights.
  - 2026-12-22: verified; `signature` covers exposure, weight and conviction, the freeze refuses an unreconciled month, and the test passes. Open edge: a frozen month with a weight-None pick would crash the scorer (0 of 122 trace months).

### 8. Scheduling

The [Celery configuration](../backend/rotation/celery.py#L386) intentionally disables scheduled updates by default. The limited active list also omits `forward-ledger-monthly`. Manual runs or a full schedule may already cover this in deployment.

- [ ] Verify the deployed schedule and ledger history before changing settings. Detect missed freezes and alert on absent or duplicate monthly records.
  - BLOCKED 2026-12-22: detection exists (`missing_months` raises on gaps or duplicates after the day-2 retry), but deployment is not verifiable from here. Beat schedules nothing unless BEAT_ACTIVE or BEAT_ALL is set, `forward-ledger-monthly` is not in ACTIVE_JOBS, and no ledger exists locally, so the freeze has likely never run here. The operator needs to confirm the deployed beat config and decide on enabling it; settings left unchanged.

## Implementation follow-up

### How to check a corrected report

1. Record the deployed commit and the report cutoff. Preserve the ledger, historical candle snapshot and previous output together. Check the ledger's first and last formation dates against the intended coverage. The gap check cannot detect months before the first surviving record.
2. Read each row's formation date, recording timestamp and entry day together. A record at 19:00 UTC on Friday 27 November 2026 came after that shortened session's close. The expected entry is Monday 30 November. A price move on Friday must not appear in that book's return.
3. Verify a book with unequal weights manually. For raw weights 4 and 1 and exposure 0.5, the invested fractions are 0.40 and 0.10. If the first holding gains 10% and the second loses 5%, their contributions are +4 and −0.5 percentage points. The portfolio gains 3.5% with zero cash yield. Use full precision until display.
4. Remove the second holding's ending mark in a test fixture. Expect missing weight 0.10, an unavailable portfolio return and an unavailable compounded portfolio total. SPY remains scoreable if both benchmark marks exist. Repeat with only SPY missing and check that the portfolio remains scoreable.
5. Reconcile the number of frozen records with scored and pending books. A book that has reached its entry close but has no later completed session is still pending. Check duplicate dates, stale source timestamps, unexplained empty portfolios and any missing or zero weights individually.
6. Compare the original and corrected monthly reports in chronological order. For each difference, isolate the effect of weight normalization, exposure, entry date and missing marks. Compound unrounded monthly returns. A gain of 10% followed by a loss of 50% leaves 55% of starting equity.

### Evidence still needed from deployment

| Check | Evidence to save | When to stop interpreting performance |
|---|---|---|
| Scheduler | Effective beat configuration, most recent job ID, exit status and recorded timestamp | No recent freeze despite a scheduled run |
| Price integrity | Exact quote dates, adjustment basis, split history and settlement evidence for missing tickers | Unresolved mark or inconsistent price basis |
| Ledger integrity | Book signatures, duplicate and gap checks, reconciliation outcome for each month | Missing or conflicting records |
| Report parity | Previous and corrected files plus the monthly difference table | Any difference without an identified cause |

The offline tests cover calculation examples. They cannot establish that the deployment has the expected data or that a previous report was complete. Do not fabricate missing historical freezes from today's model output.

The scorer now normalizes weights and applies exposure, uses the first exchange close after recording on or after formation, and aligns the benchmark to those same sessions. It requires exact daily marks. Missing invested weight or benchmark data leaves the corresponding compound return null. A missing delisting settlement remains unresolved until a verified value is available.

The freeze checks conviction, weight and exposure for the month being written. The trace computes synchronized loss from entry and peak drawdown separately. The scoring job fails on duplicate months or gaps after both scheduled retries. Scheduling remains operator-controlled.

Run `python backend/test_forward_score.py` for the offline cases. After rebuilding the backend, run `python forward_score.py` inside it against the mounted ledger. The first overwrite preserves the existing score as `forward_score.pre_normalization.json`. Compare monthly marks, pending books and compounded results before using the corrected figures. Production recalculation and schedule verification remain outstanding.
