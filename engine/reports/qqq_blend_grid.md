# Stack blended with a low-delta QQQ wheel: tuned, refuted (2026-12-24)

Script: `engine/experiments/swing_wheel/qqq_blend_grid.py`. Raw grid: `qqq_blend_grid.csv`, log `qqq_blend_grid.txt`.

**Question.** `techniques.md` row 13 (from `.cache/qqq_variants.txt:8`): putting 80% in the stack and 20% in a QQQ wheel selling 0.10-delta 30-day puts kept Sharpe the same and cut the drawdown (-8.90 vs -10.98). Can a tuned version beat the plain control, which is the stack de-levered by the same weight into T-bills (BIL)?

**Setup.**
- Wheel: 15:50 QQQ chains, calls on down+intra days, roll, expiry-day rule.
- Blend: daily rebalance.
- Grid: put delta 0.05 / 0.10 / 0.15 × days to expiry 21 / 30 / 45 × weight 10-40%. That makes 36 variants.
- Parameters picked on in-sample 2020-23; 2024+ is out-of-sample.
- Every number is compared with the same weight held in BIL instead of the wheel.

**Stack alone.** 44.90 / 2.36 / -10.98 (all) | 46.77 / 2.53 / -7.27 (in-sample) | 42.52 / 2.17 / -9.19 (out-of-sample). Worst month -5.09%.

**In-sample pick.** Puts at 0.10 delta, 21 days to expiry. It is the only cell with a positive Sharpe edge over T-bills at every weight in-sample (+0.02 to +0.03). Its worst month is 0.2-0.7 pt better than the T-bill control. The 0.05-delta row ties T-bills. The 30- and 45-day rows are at or below T-bills.

| 0.10 delta, 21 days | weight | CAGR / Sharpe / maxDD / worst month | same weight in T-bills |
|---|---|---|---|
| in-sample | 20% | 38.48 / 2.58 / -5.79 / -2.38 | 36.64 / 2.55 / -5.81 / -2.78 |
| out-of-sample | 10% | 39.93 / 2.18 / -8.30 / -4.51 | 38.33 / 2.19 / -8.27 / -4.54 |
| out-of-sample | 20% | 37.34 / 2.19 / -7.67 / -3.94 | 34.22 / 2.23 / -7.34 / -3.99 |
| out-of-sample | 30% | 34.77 / 2.18 / -8.05 / -3.37 | 30.20 / 2.27 / -6.40 / -3.44 |
| out-of-sample | 40% | 32.21 / 2.14 / -8.42 / -2.79 | 26.26 / 2.33 / -5.47 / -2.88 |
| all | 20% | 37.99 / 2.39 / -8.81 / -3.94 | (T-bill drawdown -8.83) |

**Tails.**
- Out-of-sample, in every cell of the grid, the wheel blend's drawdown and worst 3 months are equal to or worse than the T-bill control. At 30-40% weight the drawdown is worse by 1.7-3.0 pt.
- The wheel's correlation with the stack is 0.27-0.40. It is short QQQ puts, the same risk the stack already carries, so it adds to the drawdown just when the stack is falling.
- The wheel only adds CAGR (+1.6 to +6 pt out-of-sample), at a Sharpe at or below T-bills.

**Verdict: refuted as a drawdown tool.**
- The drawdown cut in row 13 is plain de-leveraging: T-bills at the same weight cut drawdown as much or more, with a higher out-of-sample Sharpe.
- If a lower drawdown is wanted, hold the extra weight in T-bills, not in a second QQQ put wheel.
- Not adopted; nothing to paper-trade.
