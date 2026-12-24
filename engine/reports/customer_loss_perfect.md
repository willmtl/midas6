# Short on a confirmed loss of a major customer: perfected, verdict refute (2026-12-24)

Lead: List 12 #37 (`customer_loss.md`). Script: `engine/experiments/customer_loss_perfect.py`.
Raw output: `customer_loss_perfect.txt`.

## Setup
- Events: EDGAR full-text 8-K, 4 queries (cached):
  - "largest customer" + "notified"
  - "loss of" + "largest customer"
  - "significant customer" + "terminate"
  - "major customer" + "notified us" (0 hits)
- Filters: one event per ticker per 180 days, close >= $3, 20-day median dollar volume >= $5M. This gives 216 events on
  151 tickers: IS (before 2024) 148, OOS 68.
- Short entry at the open 1 or 5 sessions after the event day. Hold 21/42/63/126 sessions, raw or hedged with SPY.
- Costs: 10 bp a side plus the IBorrowDesk fee at entry (median 0.28%/yr, none above 10%).
- Grid: 192 cells with IS n >= 30 = 12 single filters x lag {1,5} x 4 holds x {raw, hedged}. Ranked by the IS mean
  without the top 10% of events (the tail-robust score). OOS untouched.

## Results (short P&L per event, positive = the short made money)
- All events, 63d hedged:
  - IS: median +1.84%, mean +0.99%, without the top 10% -3.41%, win 51%
  - OOS: median +5.93%, mean -1.32%, without the top 10% -5.86%
  The median looks good, but a few squeezes wipe it out.
- Raw shorts are worse everywhere (median cell IS -6.87%, OOS -9.13% without the top 10%). 126d is the worst hold
  (OOS -22%).
- Only 7% of grid cells are OOS-positive without the top 10%, and 7% of the IS top 15.
- Best filter, event day closed down, short 63d hedged, lag 1:
  - IS n 74: median +6.53%, without the top 10% +1.55%, without the top 5 +2.62%, win 68%
  - OOS n 26: median +12.60%, without the top 10% +0.24%, without the top 5 -3.91%, win 65%
  - The 126d version of the same filter: OOS -36 to -40% without the top 10%.
- Event day closed up: IS without the top 10% -8.16%. Under $20M dollar volume: OOS median -18.9%.

Daily short book, 2% per event, overlapping, on the live stack (base all 44.9/2.36/-11.0, IS 46.8/2.53/-7.3, OOS 42.5/2.17/-9.2):

| book | alone 2017+ (all / IS / OOS) | stack + 1x | stack + 2x |
|---|---|---|---|
| all events, 63d hedged | 0.0/0.03/-12.9; -0.3/-0.08; -1.2/-0.29 | OOS 40.9/2.09/-10.6 | OOS 39.2/1.93/-12.7 |
| all events, 63d raw | - | OOS 40.5/2.08/-9.5 | OOS 38.5/1.93/-10.9 |
| event day closed down, 63d hedged | 1.1/0.54/-4.6; 1.6/0.67; 0.5/0.24/-3.5 | all 46.0/2.39/-11.0; OOS 43.2/2.18/-10.3 | OOS 43.8/2.15/-12.5 |

## Verdict: refute
- The unfiltered short loses money without its best trades, IS and OOS.
- The best filtered rule is breakeven OOS without the top 10% and negative without the top 5. It adds +0.01 OOS Sharpe
  and costs 1.1 pt of OOS maxDD.
- Exact best rule, for the record only, not to trade: short at the next open after an 8-K matching the queries above
  when the event day closed down, hedged with SPY, held 63 sessions, 2% per event.
- Blocked: the option form (put spread). Only 13 of 216 events are on names in the 210-name option store (AVGO x4, CVS x3,
  GE, LITE, NVDA, PFE, PSNL, WDC), and the store has 16:15 quotes only. That is too few to test, and no ThetaData fetch
  was made.
