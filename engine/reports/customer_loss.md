# Confirmed loss of a major customer (List 12 #37)

Script: `engine/experiments/list12/company_events.py customer_loss`. Output: `l12_company_events.txt`.

## Setup
- Events: EDGAR full-text 8-K (body or EX-99): "largest customer" + "notified", "loss of" + "largest customer",
  "significant customer" + "terminate", "major customer" + "notified us", 2016-10..2026-12. One per ticker per 180 days;
  close >= $3, 20d median dollar volume >= $5M. 213 events (148 tickers): IS 152, OOS 61.
- Benchmark: ordinary guidance cuts (8-K "lowering its" + "guidance", "reduces" + "full-year guidance", "lowers" + "full year
  outlook"), 357 events. Size matching of the cut was not done.
- Matched-move controls: same ticker, day move within 2pp, prior 21d within 10pp, away from events. Entry next open;
  forward 5/21/63 sessions minus SPY.

## Results (medians, win rate)
| | customer loss IS | OOS | guidance cut IS | OOS |
|---|---|---|---|---|
| filing-day move | +0.14% (all) | | -0.43% (all) | |
| 21d vs matched | -1.28% (44%) | +0.69% (53%) | -0.76% (47%) | -1.02% (46%) |
| 63d vs matched | -3.46% (43%) | -6.04% (40%) | -0.02% (50%) | -0.35% (48%) |
| 63d raw | -2.54% (46%) | -6.21% (41%) | +0.23% (51%) | -4.73% (42%) |

Ex-top10% means at 63d vs matched: -7.9% IS, -5.5% OOS (not one big loser).

## Verdict: lead in the stock (slow 63d drift, both halves); options not priced; revenue-share scaling blocked
- Customer-loss 8-Ks lag matched days by 3.5% (IS) and 6.0% (OOS) over 63 sessions and lag ordinary guidance cuts by 3-6pp.
  The market barely reacts on the day (+0.14% median), so the drift is not a gap continuation.
- Caveat: the text match also catches 8-Ks that only mention the risk (filing-day move is flat), so the true-loss subset
  is likely stronger and smaller; not checked by reading.
- Put spreads not priced: these are mostly small/mid caps outside the 210-name `chain_eod` store, and a 63d hold needs
  ~3-month puts whose premium likely exceeds a -3..-6% median drift.
- *Blocked part:* scaling by the customer's disclosed revenue share needs the % parsed from each 10-K concentration note.

## Next
- Read a sample of 8-Ks to keep only actual terminations, fetch 15:50 chains for the liquid ones, then price 63d put spreads.
- Paper-trade as a short-list signal before any capital.
