# Goal round 9: Sharpe 3+ without lowering return: QQQ noise-band sleeve

User 2026-12-26: Sharpe 3+ without leverage or margin, and "we cant lower return, we going to need a new way" (round 8's 3.17
cost 13 points of CAGR). Script `engine/experiments/swing_wheel/goal_round9.py`, raw output `goal_round9.txt`.

## Bills fix changes the target
Main's bills were ~0% (BIL raw close) until combo_longonly3.py moved to DTB3 (2026-12-26, rates_effect.md). On real excess
returns main + VIX gate = **69.8% / Sharpe 2.85**, IS 79.4 / 3.02, OOS 58.2 / 2.61, ex best 10 days 2.58, DD -12.9%
(old 2.99 was inflated). goal_round8.md and goal_rotation.md ran on the stale bills; their Sharpe figures are ~0.14 too high.

## Test
QQQ noise-band intraday momentum (noise_band.md, paper rule, hourly checks) as a 10th overlay column; short side buy-only via PSQ
intraday; capital use 1 on traded days (no margin). Sides both / long-only, cost 0.3 / 1 / 2 bp, with and without
"skip the day after a big move". Two refits: main objective and "keep return" (max IS Sharpe s.t. IS growth >= main).

| variant | stand-alone Sharpe (IS / OOS) | main objective refit: full CAGR / Sharpe, OOS Sharpe |
|---|---|---|
| none (refit only) | - | 66.8 / 2.91, 2.65 |
| both 0.3 bp | 1.39 (1.53 / 1.20) | 65.9 / 2.92, 2.67 |
| both 0.3 bp skip-big | 1.90 (2.23 / 1.47) | 66.9 / 2.92, 2.66 |
| both 1.0 bp skip-big | 1.66 (1.99 / 1.24) | 66.1 / 2.92, 2.67 |
| long-only, any cost | 0.70-1.16 | 66.8 / 2.91, 2.65 (weight 0) |

"Keep return" refit: weight 0 in every variant (69.8 / 2.85 = main).

## Verdict
**Refuted.** At main's return the sleeve gets no weight; the main-objective refit only reaches 2.92 by giving up ~3 points of CAGR,
the same as the refit without the sleeve. Its intraday cash takes capital from the stack, which earns more. The earlier gain
(3.02 -> 3.18, noise_band.md) came from adding it on top of a fully used account (margin) and from the stale bills.
RSI(2) checked the same day by another worktree (rsi2_main_check.txt): also refuted inside main.
