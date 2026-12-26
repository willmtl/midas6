# Goal round 5: gates refit for max IS Sharpe at the main's IS CAGR (2026-12-26)

Script: `engine/experiments/swing_wheel/goal_round5.py`. Raw output: `goal_round5.txt`.
- Objective turned around: max IS Sharpe with IS CAGR >= 77.4%.
- Weight bound 2, no margin.
- Main: 67.3 / 2.97, IS 77.4 / 3.10, OOS 55.3 / 2.80, ex best 10 2.71.

| candidate | full | IS | OOS | ex best 10 |
|---|---|---|---|---|
| main weights refit | 67.3 / 2.97 | 77.4 / 3.10 | 55.3 / 2.80 | 2.71 (the main is already this optimum) |
| stack vol target 20% / 30% + guard | 66.5 / 2.92, 67.2 / 2.95 | 77.5 / 3.04, 3.07 | 53.4 / 2.78, 54.8 / 2.80 | 2.66, 2.69 |
| overlays x0.5 / x0.75 while QQQ < 150d | 65.6 / 2.98, 66.3 / 2.98 | 77.5 / 3.17, 3.14 | 51.4 / 2.72, 52.8 / 2.75 | 2.72 |
| overlays x0.5 / x0.75 while QQQ < 200d | 65.3 / 2.96, 66.0 / 2.97 | 77.5 / 3.17, 3.14 | 50.7 / 2.66, 52.4 / 2.74 | 2.70, 2.71 |
| vol target 20% + guard + overlays x0.5 < 150d | 64.9 / 2.91 | 77.4 / 3.09 | 50.0 / 2.67 | 2.64 |

Verdict: **refuted.**
- The downtrend overlay cut lifts IS Sharpe to 3.14-3.17, but OOS falls on both CAGR and Sharpe. The IS Sharpe gain is fit, not edge.
- The vol target lowers Sharpe even in sample.
- Across rounds 1-5, the gates trade CAGR for Sharpe and never raise both out of sample.
