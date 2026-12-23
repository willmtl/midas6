# IBKR delta replay of the wheel (List 6 #8): BLOCKED, needs forward paper collection

## Idea
Replay the wheel against saved IBKR model deltas and bid/ask quotes, with both strike selectors (IBKR model delta vs the research selector on ThetaData quotes) side by side in paper. Prior: `ttt_65_american_european.md`.

## What was checked (2026-12-23)
- `engine/live/wheel_live.py` `pick()` requests `reqMktData` for the candidate strikes and reads `t.modelGreeks.delta`. It keeps candidates with spread ≤ 10% of mid + $0.05 and |delta - target| ≤ 0.10, and takes the one nearest the target delta.
- What is saved: only the chosen contract's bid/ask/delta, in a **print line** (stdout log). The state file's order log stores `[date, action, conId, fill]`.
- Not saved: the candidate chain, the other strikes' deltas, IV, undPrice, or the quote timestamp. So past decisions cannot be replayed against IBKR's deltas. `engine/live/replay.py` has a FakeIB, but it has no recorded IBKR data to feed it.
- Partial result: none (nothing recorded to replay).

## Minimal logger (description only; no live code built, per instructions)
At every `pick()` call, append one JSONL line per candidate to `engine/live/logs/pick_chain.jsonl` (not state/):
`{ts, underlying, und_price (modelGreeks.undPrice and the last trade), expiry, strike, right, conId, bid, ask, bid_size, ask_size, model_delta, model_iv, chosen: bool, target_delta}`.
This adds about 10 lines inside `pick()` with no behaviour change, written after the ticker snapshot is taken.
A daily job then puts the research selector (ThetaData 15:50 quote → `engine.vol` BS delta) on the same timestamp and expiry and records its pick. After ~3 months of wheel cycles (~12-15 decisions), compare:
1. whether the two selectors chose the same strike,
2. the delta gap at the chosen strike,
3. the premium difference at executable bid,
4. the assignment outcome at expiry.
The paper account can log both selectors from day 1.
