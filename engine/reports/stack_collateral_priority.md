# Collateral priority: wheel puts vs swing entries in one cash account (2026-12-23)

Script: `engine/experiments/swing_wheel/stack_collateral_priority.py` (needs `stack_orders_dump.py` first). Rows: `stack_collateral_priority.txt`.
Backlog: docs/things_to_try.md:85.

## Setup
- One account starts at CAP $422,594. It runs the live stack 'A+3D take 4x, wait' with wheel QQQ puts in whole contracts, plus the pullback10 4% day swing sleeve (5 slots of 6% each, whole slots).
- Stack P&L scales with contracts held / full count.
- Collateral allowance = the stack's own strike notional / equity at each sale (L = 0.96).
- Benchmark: the fractional blend `(1 - .3N) sr + .3R` from stack_sleeve_shells.py.
- A contest is either a swing entry while free collateral < one slot, or a put sale while open slots leave fewer contracts than the full count.
- Policies:
  - wheel-first: skip the entry; at a sale, close slots.
  - swing-first: buy back puts at the ask + $0.65, or sell 100-share lots when assigned; at a sale, sell fewer contracts.
  - priority (IS const): picks the side with the higher IS 2020-23 return per dollar-day. Swing 69.5 bp vs stack 16.4 bp, so it is the same as swing-first.
  - priority (quote): swing wins when its IS rate > the put's quoted mid / strike / sessions left.

## Contested days (count first)
- 157 of 163 swing signals (wheel-first) find no free collateral. The cash-secured stack uses about the whole account, so almost every entry is contested. 68 of those fall on held-share days.
- Put sales with open slots short of the full count: 3 (wheel-first), 45 (swing-first).

## Results (CAGR % / Sharpe / maxDD %)
| policy | full 2020-03.. | IS 2020-23 | OOS 2024+ |
|---|---|---|---|
| bench (fractional) | 47.93 / 2.45 / -10.98 | 50.81 / 2.60 / -6.99 | 44.29 / 2.28 / -9.19 |
| stack alone | 44.84 / 2.36 / -10.98 | 46.77 / 2.53 / -7.27 | 42.39 / 2.16 / -9.19 |
| wheel-first | 45.03 / 2.36 / -10.98 | 47.09 / 2.52 / -7.33 | 42.41 / 2.17 / -9.19 |
| swing-first = priority (IS const) | 40.77 / 2.31 / -10.41 | 41.82 / 2.44 / -6.57 | 39.42 / 2.16 / -9.19 |
| priority (quote) | 41.95 / 2.37 / -10.45 | 44.09 / 2.54 / -6.82 | 39.23 / 2.15 / -9.19 |

- Swing-first gives up about 4 CAGR points in both halves. It holds 0.90 of the full contracts on average and buys back 48 put contracts plus 24 share lots. Swing P&L is $332k, which does not cover the stack lost.
  - Its shortfall vs the benchmark (-35pt summed daily) is spread out: the top 1% of days carry only -6pt, the rest -29pt.
  - Cause: each slot (6% of equity) displaces at least one whole contract (rounded up), and that collateral stays off the wheel until the next weekly sale.
- Wheel-first is about the same as stack alone; the swing almost never fits (swing P&L $9.6k).
- Priority (quote) lands in between, with the best IS Sharpe (2.54 vs 2.52), but it trails wheel-first in OOS CAGR and Sharpe. This is noise, not a rule.

## Verdict
REFUTED as a lever under whole contracts and cash securing: no priority rule reaches the fractional benchmark.
- Wheel-first is the best whole-contract policy on CAGR in both halves.
- The IS-fit "return per dollar" priority (swing-first) loses about 4 CAGR points IS and OOS.
- The benchmark's +3 CAGR from the sleeve assumes fractional funding (in effect margin headroom). To keep it live, the sleeve needs collateral outside the wheel's cash-secured need: margin allowance or a reserved cash slice. It cannot win by preempting puts.

Shortcuts:
- The covered call buyback on sold share lots uses an assumed $0.05 half-spread + $0.65, because there are no call quotes.
- The stack's A/D/H scale with the wheel contract share.
- Freed cash is redeployed only at the next put sale.
