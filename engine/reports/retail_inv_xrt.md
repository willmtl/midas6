# Retail inventories up while sales weaken (first-published Census figures) -> XRT put spread (batch 4, idea 6)

Script: `engine/experiments/retail_inv_xrt.py`. Output: `engine/reports/retail_inv_xrt.txt`.

## Data
- ALFRED vintages of RETAILIMSA (retail inventories) and RETAILSMSA (retail sales), both from the Census MTIS release.
- ALFRED keeps vintages only from 2013-06, and fred.stlouisfed.org times out from the stack, so the data was collected with curl from the session container. For each month, the vintage date was bisected to the first day whose vintage carries month M-2; that day is the release day. The last 3 observations of each series were saved at that vintage to `engine/.cache/alfred/retail/<series>_<release>.csv`.
- 148 releases, 2013-07..2026-11. Missing: the shutdown/delay stretches (2019-01..03 and 2025-10..2026-03), where releases bunched up and the per-month search found no first print.
- XRT and SPY are Polygon daily bars. XRT's 2:1 split on 2015-09-11 is not adjusted in the cache, so the script back-adjusts it. Before that fix, the 2015-08 event showed a fake -74% move.

## Test
- Month M's first print vs M-1, both from the same vintage.
- combo = inventories up and sales down. Sales-only = sales down. Control = sales up.
- Outcomes:
  - XRT residual open->close on release day (MTIS comes out at 10:00 ET).
  - Close to +5 and +21 sessions, raw and as the residual over rolling beta x SPY.
- Split IS 2013-23 / OOS 2024+.

## Result
| | n | +21d XRT median | +21d resid median | P(resid < -5%) |
|---|---|---|---|---|
| IS combo | 33 | -0.50% | -0.68% | 6% |
| IS sales down (any) | 38 | +0.05% | +0.52% | 5% |
| IS sales up (control) | 81 | +1.03% | -0.74% | 9% |
| OOS combo | 7 | -0.67% | -0.18% | 0% |
| OOS sales up (control) | 21 | +1.93% | -0.85% | 14% |

- The combo is almost the same set as "sales down": inventories rose in 33 of the 38 IS sales-down months.
- On a residual basis, the combo is no worse than the sales-up control, IS or OOS. Its left tail is thinner than the control's.
- The worst combo outcome was 2023-02-15 (resid -9.6%), part of the 2023 bank-stress drift rather than a retail signal. Release-day open->close is tiny: +6.5 bp IS, -17 bp OOS on n=7.

## Verdict
REFUTED at the underlying level. With the market removed, the first-print "inventories up, sales down" mix predicts nothing for XRT, and neither does sales-only. No XRT put spread was priced and ThetaData was not fetched.
