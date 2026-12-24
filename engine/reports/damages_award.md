# Final damages award vs litigation reserve (List 12 #36)

Script: `engine/experiments/list12/company_events.py damages_award`. Output: `l12_company_events.txt`.

## Setup
- Events: EDGAR full-text 8-K (body or EX-99) "jury verdict", "jury" + "awarded", "awarded damages", 2016-10..2026-12.
  One per ticker per 90 days; close >= $3, 20d median dollar volume >= $5M. 170 events (103 tickers): IS 123, OOS 47.
- Split: filing mentions "appeal" (102) vs not (80). Side of the verdict (company won or lost) not separated.
- Matched-move controls (same ticker, day move within 2pp, prior 21d within 10pp) control the initial gap. Entry next open;
  forward sessions minus SPY. IS < 2024, OOS 2024+.

## Results (median vs matched, win rate)
| | IS | OOS |
|---|---|---|
| filing-day move (all) | +0.02% | |
| 21d all | +0.98% (57%) | +1.39% (58%) |
| 63d all | -1.55% (47%) | +1.47% (56%) |
| 21d appeal mentioned | +0.95% (56%) | +2.53% (64%) |
| 63d appeal mentioned | -2.05% (47%) | +1.88% (54%) |
| 21d no appeal | +0.96% (59%) | +1.10% (53%) |
| 63d no appeal | +1.73% (54%) | +0.09% (53%) |

- 21d median about +1% in both periods, but the mean without the top 10% is negative (IS -0.92%, OOS -1.07%) and p10/p90 are
  about -12% / +12%: the median edge is small against symmetric tails.
- 63d sign flips between IS and OOS.

## Verdict
Refuted (weak lead at most): +1% 21d median vs matched in both periods, but it does not survive removing the top decile.
- *Blocked part:* award vs litigation reserve needs both dollar amounts parsed (8-K award, 10-Q contingency note); which side
  won is not tagged.
