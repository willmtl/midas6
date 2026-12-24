# Wheel-stack decisions on early-close days (List 7 #10, 2026-12-23)

Script `engine/experiments/gapday/halfday_decisions.py` (fetch mode pulls ThetaData `chain_5m`), raw
`halfday_decisions.txt`. Prior: `ttt_67_short_sessions.md` (IV mechanics only); backlog item 51.

**Setup.**
- 13 XNYS 13:00 closes 2020-2026. The live stack ('A+3D take 4x, wait') placed 39 orders on 9 of them: D 30, H 4,
  wheel 3, A 2.
- Each order is priced on the same contract three ways:
  - bt = the backtest's cached 15:50 quote (on a half day that is after the close, so it is not tradable);
  - early = executable at 12:45, 15 min before the close;
  - next = the same contract at the next session's 15:50.
- Sell at the bid, buy at the ask. Cash in % of equity; + = better for the stack.

| | orders | sum, pt | median per order | days better | worst / best day |
|---|---|---|---|---|---|
| early - backtest | 39 | +0.21 | +0.014 | 6 of 9 | -0.22 / +0.13 |
| early - next | 39 | +2.51 | +0.053 | 6 of 9 | -0.22 / +1.22 |

- **The backtest's half-day fills are realistic.** Executing at 12:45 is within ±0.2 pt per day of the simulated
  after-close quote (slightly better overall). No backtest correction is needed.
- **Trading at 12:45 beats waiting for the next session**, but the evidence is thin and driven by direction:
  - The 3 wheel put sales (2020-11-27, 2020-12-24, 2024-11-29) each collected +0.16 to +0.27 pt more by trading early.
    That is the premium lost over the holiday break (idle collateral), and QQQ rose after all 3.
  - D sums to +1.76 pt, but 2021-11-26 alone contributes +1.22 (closing a D put before the Omicron rebound).
  - Without that day: +1.29 pt, 5 of 8 days better. The OOS days 2024-11-29, 2025-07-03 and 2025-11-28 are
    -0.22 / -0.05 / -0.00: no edge OOS.
- Overnight exposure: trading early adds the holiday break to the short put's exposure. On these 9 breaks the next-close
  QQQ moves were -1.5% to +2.2%, and none hurt the wheel.
- **Verdict.** Keep the live rule (`wheel_live.py` already works orders 12:30-13:00 on early closes). The idle-collateral
  argument favours trading on the half day. n = 3 wheel orders, so this is a mechanical check, not an edge.
