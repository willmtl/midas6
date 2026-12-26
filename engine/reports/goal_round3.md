# Goal round 3: robustness of "overlays smaller while QQQ is in a downtrend" (2026-12-26)

Script: `engine/experiments/swing_wheel/goal_round3.py`. Raw output: `goal_round3.txt`.
- Grid: overlay multiplier 0.25 / 0.5 / 0.75 while QQQ < its 150 / 200 / 250-day average (prior close).
- Weights refit each time, bound 2, no margin (pro-rata cut).
- Goal rule: full and OOS CAGR and Sharpe >= main, and ex best 10 days >= main.
- Bootstrap = P(better full CAGR and Sharpe), 500 paired block paths.
- Main: 67.3 / 2.97, OOS 55.3 / 2.80, ex best 10 2.71.

| trend | mult | full | IS | OOS | ex best 10 | goal | bootstrap | shares % per trade above / below |
|---|---|---|---|---|---|---|---|---|
| 150 | 0.25 | 67.4 / 3.01 | 77.5 / 3.11 | 55.2 / 2.89 | 2.75 | no (OOS CAGR -0.1) | 50% | 10.0 / 2.5 |
| 150 | 0.50 | 68.4 / 2.98 / -14.2 | 77.2 / 3.10 | 57.6 / 2.81 | 2.72 | yes | 55% | 6.9 / 3.5 |
| 150 | 0.75 | 67.9 / 2.97 / -13.3 | 77.9 / 3.10 | 55.9 / 2.81 | 2.72 | yes | 57% | 4.9 / 3.7 |
| 200 | 0.25 | 66.0 / 2.96 | 77.1 / 3.10 | 52.8 / 2.76 | 2.70 | no | 36% | 10.0 / 2.5 |
| 200 | 0.50 | 67.5 / 2.99 / -13.3 | 75.9 / 3.10 | 57.3 / 2.84 | 2.73 | yes | 50% | 6.4 / 3.2 |
| 200 | 0.75 | 67.5 / 2.97 | 76.9 / 3.10 | 56.2 / 2.79 | 2.71 | no | 40% | 4.3 / 3.2 |
| 250 | 0.25-0.75 | 68.3-68.9 / 2.93-2.97 | 78.9-81.4 | 52.9-55.6 / 2.71-2.80 | 2.67-2.71 | no | 39-50% | |

Verdict: **not adopted, noise-level.**
- 3 of 9 neighbours pass, but they are scattered: 200d/0.50 passes while its neighbours 200d/0.75 and 250d/0.50 fail.
- The gain is at most +1.1 CAGR points and +0.02 Sharpe.
- The bootstrap is a coin flip (36-57%).
- Max DD is worse in every passing cell (-13.3 to -14.2 vs -12.5).
- The bigger shares weight (up to 6.9% per trade) adds single-stock concentration for no reliable gain.
- Main strategy unchanged.
