# VXX put swap after a spike (cut new QQQ wheel put, fund VXX put spread)

Script: `engine/experiments/vxx_qqq_put_swap.py`, output `vxx_qqq_put_swap.txt`.
Events: the 15 VXX spike put-spread entries (`vxx_spike_putspread.md`: VIX > 26, VIX/VIX3M <= 1.15, incl. 1.2x add-on).
Matched against the live stack's wheel put sales (stack_ns.pkl) filled within 5 sessions of the entry. Cut share s of those
puts (P&L at bid/ask 15:50, or intrinsic) and put s x 5% of equity into the VXX spread. Also charged: the stack's return on
the 5% tied up for the ~5-month VXX hold (opportunity cost).

## Results (change, pt of equity, sum over events)
| s | events with a sale | sum | IS 2020-23 | OOS 2024+ | median | win | worst | best | ex-best |
|---|---|---|---|---|---|---|---|---|---|
| 0.25 | 8/15 | +1.87 | +1.91 | -0.04 | +0.12 | 50% | -0.26 | +1.00 | +0.87 |
| 0.50 | 8/15 | +3.74 | +3.83 | -0.09 | +0.24 | 50% | -0.51 | +2.00 | +1.74 |
| 1.00 | 8/15 | +7.48 | +7.65 | -0.17 | +0.48 | 50% | -1.03 | +4.00 | +3.47 |

- 7 of 15 spikes (all of 2020, 2025-03/04) had no wheel put sale that week (wheel held shares or was idle): nothing to swap.
- All gain is IS; OOS (4 events) is slightly negative. Win rate 50%; half the sum is one event.
- "Vol keeps rising" (VIX 5 sessions later > entry): n=1 (-0.12 at s=1); untestable.

## Verdict
Not adopted. IS-only gain on 8 events, OOS flat-to-negative, coin-flip win rate; VXX spike trade stands on its own
(`vxx_spike_putspread.md`), no reason to tie it to the wheel put budget.
