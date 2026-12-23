# Wheel at the contract count actually needed (displayed size, clipping, partial rolls)

Script `engine/experiments/list9/wheel_fill_size.py`, output `wheel_fill_size.txt`. Idea (List 9 #1): replay the wheel at the
real order size using timestamped bid sizes and partial fills. The 2026-12-16 review (RESEARCH_LOG ~line 8801) called it
untestable because EOD chains have no sizes. The cached ThetaData 5m chains do carry `bid_size`/`ask_size`, so the size half
is now testable; the partial-fill half is still blocked (no fill log).

Orders: `engine/.cache/studies/stack_orders.parquet` (live stack A+3D take 4x, wait; ~$208k account; wheel 9-21 contracts).
1,130 of 2,727 legs have a cached 15:50 5m quote (cache only, no fetch). Size = displayed NBBO size on our side at 15:50.

## Results at the live size (1x)
| sleeve | legs | order fits displayed size | IS / OOS | median displayed | excess 1 tick worse | excess 1 spread worse (% of premium) | split 15:50 + 15:55, legs unfilled |
|---|---|---|---|---|---|---|---|
| wheel | 224 | 59% | 50% / 76% | 20 | -$808 | -$21,921 (-3.6%) | 4% |
| A | 243 | 78% | 74% / 81% | 53 | -$968 | -$10,670 (-3.5%) | 2% |
| D | 604 | 49% | 43% / 56% | 24 | -$4,401 | -$69,787 (-3.4%) | 8% |
| H | 59 | 53% | 49% / 64% | 13 | -$230 | -$13,940 (-3.7%) | 2% |

Scaling the account: wheel orders fit 39% of legs at 2x, 13% at 5x and 6% at 10x. The full-spread bound rises to -5.5%, -7.4%
and -8.4% of premium.

## Reading
- Displayed size is not depth: QQQ market makers refresh. The true cost of the excess lies between the 1-tick case
  (negligible, -0.13% of wheel premium) and the full-spread bound (-3.6%). A worst-case -3.6% of premium on the wheel is
  ~$22k over 6.7 years at this size: a haircut, not a flipped verdict.
- Splitting the order across the 15:50 and 15:55 marks fills all but 4% of wheel legs at the live size. The price change
  between marks (+$7.3k over all wheel legs) is market drift, not a cost estimate.
- The wheel does not roll same-day in this stack (buy-back and new sale fall on different days), so "part of a roll fills"
  never arises at 1x in the cached sample.
- Size matters above ~2x the current account; below that the backtest's 15:50 bid/ask is close to executable.

## Blocked part
Partial fills and the queue (how much of a resting limit at the bid or at mid actually fills) need the live runner to log
order size, displayed size, fills and cancels per order. Nothing in engine/live records that today.

Verdict: **no change at the current size; partial-fill half blocked.**
