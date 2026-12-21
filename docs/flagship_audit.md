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

- [ ] For a complete book with positive total weight, compute `exposure * sum(weight * return) / sum(weight)`. Define handling for cash-only books, invalid weights and incomplete marks.
- [ ] Preserve the original ledger and previous scores. Recompute all available periods, compare old and corrected monthly and compounded returns, and flag periods with unresolved data.

### 2. Test coverage

The [existing test](../backend/test_forward_score.py) passed locally because its weights already sum to one and it never exercises half exposure.

- [ ] Add the two cases above, unequal conviction weights, losses and a multi-month compounding check. Verify that scaling every raw weight by the same positive factor leaves performance unchanged.

## P1 — Check the evidence behind each return

### 3. Recording time

The [freeze step](../backend/survivorship_smallcap_study.py#L5121) can record a prior formation date. The scorer ignores `recorded_at`, so returns earned before recording can enter the forward record. The frequency of late records is unknown.

- [ ] Retain formation, recording and first executable timestamps. Separate retrospective returns from forward results and align benchmark dates. Test a late freeze across a weekend.

### 4. Stale prices and delistings

The [price query](../backend/forward_score.py#L41) accepts any earlier close without returning its date. A suspended or delisted holding can keep an old mark indefinitely. The [historical engine](../backend/survivorship_smallcap_study.py#L2148) recognizes total losses for some confirmed distressed delistings.

- [ ] Return quote dates, check freshness against trading sessions and reconcile confirmed corporate actions. Report unresolved marks separately. Test holidays, suspensions and confirmed delistings.

### 5. Missing observations

The [scorer](../backend/forward_score.py#L21) lists missing holdings but gives them zero contribution. A missing SPY return compounds as zero.

- [ ] Show missing portfolio weight and benchmark coverage. Mark incomplete periods and affected cumulative comparisons as provisional. Test a missing position with positive weight and a missing benchmark.

### 6. Portfolio drawdown

The [basket MAE calculation](../backend/survivorship_smallcap_study.py#L2344) averages individual worst excursions, which can occur on different dates. For two equal initial holdings with cumulative returns of −20% and +20% on day one and +20% and −20% on day two, the basket is flat at both closes while the average worst excursion is −20%. This finding is specific to `basket_mae`.

- [ ] Build synchronized portfolio equity from daily marks. Measure loss from entry and peak-to-trough drawdown separately. Keep the example as a regression test.

## P2 — Verify reconciliation and operations

### 7. Reconciliation

The [live comparison](../backend/survivorship_smallcap_study.py#L5102) checks ticker lists for the latest common month. Matching lists can hide different allocations.

- [ ] Compare the exact frozen month, conviction weights, exposure and effective allocations. Test identical tickers with different weights.

### 8. Scheduling

The [Celery configuration](../backend/rotation/celery.py#L386) intentionally disables scheduled updates by default. The limited active list also omits `forward-ledger-monthly`. Manual runs or a full schedule may already cover this in deployment.

- [ ] Verify the deployed schedule and ledger history before changing settings. Detect missed freezes and alert on absent or duplicate monthly records.

## Implementation follow-up

The scorer now normalizes weights and applies exposure, uses the first exchange close after recording on or after formation, and aligns the benchmark to those same sessions. It requires exact daily marks. Missing invested weight or benchmark data leaves the corresponding compound return null. A missing delisting settlement remains unresolved until a verified value is available.

The freeze checks conviction, weight and exposure for the month being written. The trace computes synchronized loss from entry and peak drawdown separately. The scoring job fails on duplicate months or gaps after both scheduled retries. Scheduling remains operator-controlled.

Run `python backend/test_forward_score.py` for the offline cases. After rebuilding the backend, run `python forward_score.py` inside it against the mounted ledger. The first overwrite preserves the existing score as `forward_score.pre_normalization.json`. Compare monthly marks, pending books and compounded results before using the corrected figures. Production recalculation and schedule verification remain outstanding.
