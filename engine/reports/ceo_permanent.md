# Internal vs external permanent CEO after an interim (List 12 #39)

Script: `engine/experiments/list12/company_events.py ceo_permanent`. Output: `l12_company_events.txt`.

## Setup
- Internal: EDGAR full-text 8-K interim CEO named permanent ("interim chief executive officer" + "permanent" phrasing).
  13 events (13 tickers): IS 9, OOS 4.
- External: "succeeds interim chief executive officer" style 8-Ks minus the internal set. 52 events (49 tickers): IS 30, OOS 22.
- One per ticker per 180 days; close >= $3, 20d median dollar volume >= $5M. Matched-move controls (same ticker, day move
  within 2pp, prior 21d within 10pp) stand in for the gap and drawdown match. Entry next open; forward sessions minus SPY.

## Results (median vs matched, win rate)
| | internal IS | OOS | external IS | OOS |
|---|---|---|---|---|
| 21d | -7.89% (0% of 8) | -3.38% (25% of 4) | -1.10% (48%) | +4.21% (53%) |
| 63d | -6.87% (12%) | +8.98% (75%) | +0.99% (52%) | +0.73% (53%) |

- Internal set is tiny and flips sign at 63d. External set is flat in both periods (win rate near 50%).
- Internal prior 21d median -6.5%: these firms were already falling.

## Verdict
Blocked: too few internal-promotion events in the full-text search (13); external hires show no drift.
- *Blocked part:* industry matching (SIC peers) and a larger internal set (parse 8-K Item 5.02 text for "interim" dropped
  from the title) were not built.
