# Reused longer-dated QQQ put vs the monthly H put spread, full stack (List 10 #1)

Script: `engine/experiments/stack_long_put_reuse.py`; output `stack_long_put_reuse.txt`.
Prior result: RESEARCH_LOG ~line 8673 and `wheel_tail_hedge.py` (lines 3973-4016). That test used the bare wheel and booked hedge cash flows. Its "90d" puts were actually capped at ≤60 DTE by the stack's chain.

## Setup
- Basket: stack legs (wheel + A + D + H + adj + mgn, from `ttt_stack_legs.parquet`), with H swapped for the alternative: tot - H + alt / equity.
- H re-marked at executable prices: entry ask(long) - bid(short); daily bid(long) - ask(short), floored at 0; intrinsic at expiry; $0.65 per contract per leg.
- Long puts:
  - Bought at the ask from ThetaData EOD chains up to 800 DTE (leaps_dip `chain_day` / `marks`).
  - Marked daily at the close bid, sold at the bid when ≤ `left` days remain or at 4x the entry price.
- Equal premium: the long-put P&L is scaled so total premium paid equals H's at exec prices ($1.02M over 2020-03..2026). That works out to 1.6-3.3x notional.
- Not included:
  - The 4%-day swing sleeve is not in the basket. It is stock-only, so there is no option overlap, but the drawdowns here exclude it.
  - Mark-time mismatch: the long puts are marked at the EOD close and H at 15:50.

## Result (CAGR / Sharpe / maxDD; DD in 2020-03/04, 2022, 2025-03/04)

| variant | full | IS 2020-23 | OOS 2024+ | DD windows |
|---|---|---|---|---|
| no hedge | 46.15 / 2.01 / -13.49 | 47.02 / 2.12 / -10.85 | 45.04 / 1.89 / -13.49 | -5.70, -9.88, -12.74 |
| H, mid marks | 46.22 / 2.34 / -10.95 | 48.48 / 2.47 / -8.24 | 43.35 / 2.17 / -10.95 | -6.00, -7.28, -7.48 |
| **H, exec marks** | 44.06 / 2.21 / -11.01 | 46.12 / 2.34 / -8.34 | 41.45 / 2.06 / -11.01 | -6.17, -7.69, -7.72 |
| put 10% OTM 90d, out@30d | 28.79 / 1.35 / -19.80 | 25.77 / 1.19 / -19.80 | 32.82 / 1.60 / -13.14 | -8.67, -19.80, -10.28 |
| put 10% OTM 120d, out@45d, take 4x (best long put) | 31.50 / 1.63 / -17.02 | 28.29 / 1.50 / -17.02 | 35.77 / 1.80 / -13.01 | -8.21, -15.30, -10.68 |
| put 10% OTM 180d, out@60d, take 4x | 31.44 / 1.49 / -18.30 | 29.60 / 1.33 / -18.30 | 33.86 / 1.75 / -12.92 | -8.74, -18.30, -9.73 |

Hedge $ P&L:
- H exec: -$78k.
  - Its top 3 weeks pay +$98k; excluding them, -$176k.
  - It pays +$85k in the 5 worst no-hedge weeks.
- Long puts: -$416k to -$492k.
  - Their top 3 weeks are +$116-178k (2025-04-06 in every variant); excluding them, -$550k to -$643k.
  - They pay +$103-167k in the 5 worst weeks.

## Verdict
Refuted.
- At the same premium budget, every reused long put loses 15-17 pt of CAGR and has a worse maxDD (-17% to -20% vs -11%).
- The 2022 bear is the failure. Slow grinding declines rarely reach a 10% OTM put before theta and the roll eat it, and 2.4x notional of decay costs ~$200k IS and ~$200-280k OOS.
- The monthly H spread keeps its drawdown edge under exec marks. Exec marks cost it about 2.1 pt of CAGR vs mid marks (44.06 vs 46.22); it still beats no hedge on Sharpe and DD in both periods.
- The earlier bare-wheel improvement does not carry over to the stack.

Fix during the run: the first version of `h_exec` charged the H premium twice (exec sum -$1.10M); corrected before these numbers.
