# Going-concern warning removed (List 12 #34)

Script: `engine/experiments/list12/company_events.py going_concern_removed`. Output: `l12_company_events.txt`.

## Setup
- Events: EDGAR full-text 10-K and 10-Q (searched separately; efts returns 0 hits for a multi-form filter): "substantial doubt"
  + "has been alleviated", "substantial doubt" + "no longer exists", "alleviated the substantial doubt", 2016-10..2026-12.
  First filing per ticker per 365 days (the first qualifying filing). This is the company's own statement that the doubt is
  gone; the auditor's opinion itself is not parsed.
- Liquid names only: close >= $3, 20d median dollar volume >= $5M. 59 events (51 tickers): IS 33, OOS 26.
- Benchmark: matched-move controls (same ticker, day move within 2pp, prior 21d within 10pp), which stand in for "similarly
  distressed firms": the same company's own comparable sessions. Entry next open; forward 5/21/63 sessions minus SPY.

## Results (medians, win rate)
| | IS raw | IS vs matched | OOS raw | OOS vs matched |
|---|---|---|---|---|
| 5d | -3.73% (30%) | -2.93% (37%) | +0.95% (54%) | +1.21% (62%) |
| 21d | -8.47% (24%) | -5.64% (30%) | +3.63% (54%) | +3.79% (56%) |
| 63d | -7.68% (36%) | -4.58% (41%) | -7.73% (46%) | +1.62% (56%) |

## Verdict: refuted
- The sign flips between halves: IS the stock keeps falling after the doubt is lifted (21d -5.6% vs matched, 30% win);
  OOS it rises (+3.8%, 56%). OOS ex-top10% mean +12.8% at 21d is a few big winners. No call spread rule survives.
- Call spreads not priced: most of these names are outside the option chain store, and the stock signal fails first.
