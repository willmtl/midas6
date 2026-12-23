# PJM capacity auction results and power producers (2026-12-23)

Script: `engine/experiments/policy_event_moves.py`. Output: `engine/reports/policy_event_moves.txt` (PJM section).

## Idea
After PJM publishes Base Residual Auction (BRA) results, buy the producers most exposed to PJM capacity prices (call
spreads) when the clearing price surprises.

## Data
- Event dates and RTO clearing prices come from the PJM BRA reports and press coverage, found by web search.
  - 2022/23 auction: released 2021-06-02.
  - 2023/24 auction: released 2022-06-21.
  - 2024/25 auction: released 2023-02-28. The exact day is uncertain (Feb 27 or 28), which the 2-session window covers.
  - 2025/26 auction: released 2024-07-30.
  - 2026/27 auction: released 2025-07-22.
  - 2027/28 auction: released 2025-12-17.
  - 2028/29 auction: released 2026-07-14.
  - The 2029/30 results came out 2026-12-22, so there are no bars after them yet.
- That gives 7 events: 3 in-sample (IS, 2020-23) and 4 out-of-sample (OOS, 2024+).
- No pre-auction consensus is available for free, so the size of the surprise is unknown. The only surprise everyone
  recognised is 2024-07-30, when the price jumped from $28.92 to $269.92. The 2025-26 auctions cleared at the cap,
  which was expected.
- Zone exposure is qualitative.
  - Heavily PJM: CEG, TLN, and PEG's nuclear fleet.
  - Partly PJM: VST and NRG.
  - EXC owns only wires after its 2022 spin-off of CEG.

## Test
Shares only. Excess return over XLU from the close before the release to the close of the next session. Each move is
also expressed as a z-score against the name's 2-session excess sd over the prior 250 sessions.

## Result
- **2024-07-30:** CEG +8.1% (z +2.2), VST +9.4% (z +2.6), TLN +11.2% (z +3.9). NRG -0.7%.
- **2025-07-22, cap clear:** TLN +8.9% (z +1.8), VST +5.9% (z +1.0).
- **Every other event:** basket |z| below 1.
- **By period:**
  - IS: basket median +0.08%, no event with |z| > 2.
  - OOS: basket median +2.17%, made entirely of the July 2024 and July 2025 events.
- The window includes the reaction itself, so this is an upper bound for any trade entered after the result is public.

## Verdict
Refuted as a strategy: not testable for a repeatable edge.
- There are 7 events, and only 1 real surprise. That surprise has no IS counterpart.
- No ThetaData was fetched, because the share effect does not hold in IS.
- To unblock it: a pre-auction consensus price (broker or PJM-forward surveys), and enough auctions for a surprise
  sample. PJM now runs about 2 auctions a year, so this needs forward collection.
