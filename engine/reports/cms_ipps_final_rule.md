# CMS final Medicare inpatient (IPPS) rule vs the proposal: hospital operators (2026-12-23)

Script: `engine/experiments/policy_event_moves.py`. Output: `engine/reports/policy_event_moves.txt` (CMS section).

## Idea
When the final IPPS payment update comes in above or below the April proposal, trade the hospital operators (HCA,
THC, UHS, CYH) against their peers.

## Data
Final rule release dates (CMS fact sheets / AAMC, found by web search):

| Release date | Fiscal year |
|---|---|
| 2020-09-02 | FY21 |
| 2021-08-02 | FY22 |
| 2022-08-01 | FY23 |
| 2023-08-01 | FY24 |
| 2024-08-01 | FY25 |
| 2025-07-31 | FY26 |
| 2026-07-31 | FY27 |

- **n = 7** (4 IS, 3 OOS). That is far too few for any statistical claim.
- The final-vs-proposed updates were checked only for FY26 (2.4% proposed, 2.6% final). Earlier years are from memory:
  - FY21: 3.1 → 2.9
  - FY22: 2.8 → 2.5
  - FY23: 3.2 → 4.3
  - FY24: 2.8 → 3.1
  - FY25: 2.6 → 2.9
- The FY27 proposal figure was not found (final 2.3%).

## Test
Shares, excess over XLV, from the close before the release to the close of the next session. Each move is also a z-score
against the name's own 2-session excess sd.

## Result
- No event has |z| > 2 for the basket or for any single name.
- Basket mean z by event: +0.5, -0.2, -0.2, -0.4, -1.2, +0.4, +1.0.
- The move does not follow the surprise. The largest upside surprise (FY23, +1.1 pp) gives basket z -0.2. FY25 (+0.3 pp)
  gives z -1.2, the worst event.
- IS basket median -0.98%, OOS +0.81%.
- The releases fall inside the hospitals' late-July earnings weeks, which confounds the window.

## Verdict
Refuted. There is no visible reaction to the rule. The surprise is small (0.2-1.1 pp) and mostly anticipated from the
proposal. No ThetaData was fetched.
