# Tender-offer proration results (List 12 #32)

Script: `engine/experiments/list12/company_events.py tender_proration`. Output: `l12_company_events.txt`.

## Setup
- Events: EDGAR full-text 8-K (body or EX-99): "final proration factor", "tender offer" + "proration factor of",
  "final results" + "tender offer" + "proration", 2016-10..2026-12. One per ticker per 180 days; close >= $3,
  20d median dollar volume >= $5M. 82 events (64 tickers): IS 68, OOS 14. Issuers that file results only on SC TO-I/A
  (no 8-K) are missed: efts returns 0 hits when the form filter lists several forms.
- Benchmark: ordinary buyback announcements (8-K "new share repurchase program"), 825 events. Size matching was not done
  (needs the dollar amount parsed from each release); matched-move controls (same ticker, day move within 2pp, prior
  21d within 10pp) stand in.
- Entry next session's open; forward 5/21/63 sessions minus SPY.

## Results (medians, win rate)
| | proration IS | proration OOS | buyback IS | buyback OOS |
|---|---|---|---|---|
| results-day move | +0.14% (all) | | +0.57% (all) | |
| 21d vs matched | +0.69% (55%) | -0.38% (50%) | -0.30% (48%) | -1.01% (45%) |
| 63d vs matched | +1.81% (56%) | -0.61% (50%) | -1.29% (47%) | -2.77% (43%) |
| 63d raw | +0.02% (50%) | -0.81% (50%) | -1.28% (45%) | -2.96% (41%) |

## Verdict: refuted
- Once proration is public the stock neither continues nor reverses in a way that holds: IS 63d +1.8% vs matched turns
  -0.6% OOS (n 14). Ex-top10% means -2.3% OOS.
- Proration events do beat ordinary buyback announcements by ~2pp at 63d in both halves, but only because buyback names lag
  (IS -1.3%, OOS -2.8%); a long after proration is still flat. No option trade to price.
