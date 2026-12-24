# Backlog cancellations while headline backlog flat (List 12 #40)

Script: `engine/experiments/list12/company_events.py backlog_cancel`. Output: `l12_company_events.txt`.

## Setup
- Events: EDGAR full-text 8-K (body or EX-99) "backlog" + "cancellations", "backlog" + "order cancellations",
  "backlog" + "push-outs", 2016-10..2026-12. One per ticker per 180 days; close >= $3, 20d median dollar volume >= $5M.
  590 events (158 tickers): IS 415, OOS 175.
- Benchmark, backlog growth rule: "record backlog" minus the cancellation set, 448 events (174 tickers).
- Not restricted to industrials and not filtered on a flat headline backlog (needs the backlog number parsed per filing).
- Matched-move controls (same ticker, day move within 2pp, prior 21d within 10pp). Entry next open; forward minus SPY.

## Results (median vs matched, win rate)
| | cancellations IS | OOS | record backlog IS | OOS |
|---|---|---|---|---|
| filing-day move (all) | +0.07% | | +0.26% | |
| 5d | -0.08% (49%) | -0.46% (46%) | +0.49% (53%) | +0.21% (52%) |
| 21d | -0.47% (48%) | -1.87% (43%) | -0.30% (49%) | -1.41% (41%) |
| 63d | +0.16% (51%) | +1.14% (55%) | -4.12% (36%) | +0.89% (51%) |

- Cancellation mentions carry no drift: medians within ±2% and win rates near 50% in both periods; 21d OOS -1.87% is
  matched by the record-backlog set (-1.41%), so it is market-wide, not the event.
- Record-backlog IS 63d -4.12% (36%) does not hold OOS (+0.89%).

## Verdict
Refuted on the broad keyword version. Put spreads not priced (no stock drift to sell).
- *Blocked part:* industrials-only (SIC 3400-3999) with headline backlog flat quarter over quarter needs backlog dollars
  parsed from each filing; most cancellation mentions are boilerplate risk language, so a parsed version is the only one
  worth retrying.
