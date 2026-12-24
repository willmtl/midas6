# Product recall sized by disclosed charge or reserve (List 12 #35)

Script: `engine/experiments/list12/company_events.py recall_reserve`. Output: `l12_company_events.txt`.

## Setup
- Recall with a quantified charge: EDGAR full-text 8-K (body or EX-99) "recall-related" + "charge", "recall" + "reserve of",
  "recall" + "charge of approximately", 2016-10..2026-12. 74 events (45 tickers): IS 55, OOS 19.
- Benchmark, recall headline without a charge: "voluntary recall", "product recall" minus the charge set. 357 events
  (116 tickers): IS 262, OOS 95.
- One per ticker per 90 days; close >= $3, 20d median dollar volume >= $5M. Matched-move controls (same ticker, day move
  within 2pp, prior 21d within 10pp, away from events). Entry next open; forward sessions minus SPY. IS < 2024, OOS 2024+.

## Results (median vs matched, win rate)
| | charge/reserve IS | OOS | headline only IS | OOS |
|---|---|---|---|---|
| filing-day move (all) | -0.56% | | -0.10% | |
| 5d | -0.84% (41%) | +0.30% (50%) | -0.16% (49%) | -1.82% (32%) |
| 21d | -1.27% (47%) | +0.54% (50%) | -0.65% (47%) | -3.24% (38%) |
| 63d | -1.98% (45%) | +0.86% (50%) | +1.17% (52%) | -6.57% (41%) |

- Charge set: IS drifts down, OOS (19 events) flat to up; sign flips. 63d p10/p90 about -16% / +21%: tails both ways.
- Headline set: flat IS, down OOS. The idea predicts the opposite ordering (charge set worse than headline set); OOS has it
  backwards.

## Verdict
Refuted: a disclosed recall charge gives no consistent follow-through vs headline-only recalls; IS/OOS signs disagree.
- *Blocked part:* sizing the reserve against operating profit needs the dollar amount parsed from each 8-K plus trailing
  operating income (XBRL); put spreads not priced since the stock-level edge is absent.
