# Which midpoint fills are worth getting (List 7 #9, 2026-12-23): BLOCKED (needs forward collection)

**Idea.** Use actual filled and cancelled wheel orders to compare waiting, repricing and skipping, including the P&L of
missed trades.

**Why blocked.**
- No order history exists. `engine/live/wheel_live.py` logs orders in `wheel_state.json` before sending, but there is
  no state file in this worktree or in the project folder: the live wheel has not transmitted orders, so there is no
  fill/cancel record.
- The idea requires real fills, which simulated NBBO cannot stand in for.

**Existing partial evidence (simulated, not real fills).**
- `wheel_fill_size.txt`: wheel legs fit the displayed size 59% of the time (IS 50%, OOS 76%). One extra spread costs
  -3.6% of premium.
- `stack_cal_fill.md`: the calendar at realistic fills.
- `wheel_mid_lev.txt`: mid vs leverage.
- Together these bound the cost of crossing. They do not show the fill rate at mid.

**What unblocks it.** Forward collection.
- `wheel_live.py --live` already works the order at mid for 120 s and then reaches toward the far side (`--reach`).
- Log every attempt (time, NBBO, limit, filled qty, cancel), keeping the per-attempt record when overwriting
  `wheel_state.json`, or in a separate append-only log.
- After about 30 orders, compare: (a) mid fill rate; (b) the P&L of skipped weeks (the put's 7-day outcome from
  `chain_5m`); (c) repricing steps.
- Same need as the memory note calendar-paper-trade-todo.

Partial result: none new.
