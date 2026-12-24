# Netting opposing orders across sleeves (2026-12-23)

Script: `engine/experiments/swing_wheel/stack_netting.py`. Order log from `stack_orders_dump.py` (`engine/.cache/studies/stack_orders.parquet`). Rows: `stack_netting.txt`.
Backlog: docs/things_to_try.md:195.

## Setup
- Every option order of the live stack 'A+3D take 4x, wait' from 2020-03 on: 2,727 orders (wheel 245, A 246, H 622, D 1,614).
- Crossed = same session, same contract (right, strike, expiry), opposite sides, different sleeves.
- Savings per crossed contract = full spread x 100 + 2 x $0.65.
- The swing sleeve trades stock only, so it has no option overlap.

## Count
- Sessions with orders from 2+ sleeves: 131 of 732.
- Exact crosses: **0** (savings $0, IS and OOS).
- Near misses (same expiry, opposite side, strike within $2): 0.
- Same contract, same side, across sleeves: 2 orders.
- Opposite positions in one contract held by two sleeves at once: 4 pairs over 6 years.
- Median days to expiry at order: wheel 7, A 7, D 22, H 28.

## Why ~0
The 7d sleeves sell at different deltas: wheel 0.20, A 0.10 short / 0.02 long, D 0.15. D's 30d longs and H's 2/8% OTM monthly spread use different expiries or strikes, and they mostly trade on different days.

## Verdict
REFUTED (nothing to net). Overlap is ~0, so internal crossing saves ~$0. Drop the idea.

Limit: the wheel's covered calls are not in the order log, because the stack log held no 'sold C' rows. Both the wheel and D sell short-dated calls, which is the same side, so they cannot cross.
