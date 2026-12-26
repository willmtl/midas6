# Main strategy switched by market condition, low-parameter (2026-12-26)

Script: `engine/experiments/swing_wheel/goal_regime.py`. Raw output: `goal_regime.txt`.
User goal: higher CAGR and higher Sharpe, less margin, switch by conditions.
- Each candidate adds 1-3 parameters to the main weights and refits the weights with the main objective.
- No margin on any day.
- Pass = full, IS and OOS CAGR and Sharpe all >= main, and ex best 10 days >= main.
- Main: 67.3 / 2.97, IS 77.4 / 3.10, OOS 55.3 / 2.80.

| candidate (IS-picked) | full | IS | OOS | pass |
|---|---|---|---|---|
| stack guard level (any condition: 5d vol 30/35/40%, QQQ < 200d, VXN > 30) | IS picks level 1 = guard off: 72.1 / 2.92 | 84.4 / 3.10 | 57.4 / 2.67 | no (OOS Sharpe) |
| overlays x0.5 while QQQ < 200d | 66.3 / 2.98 | 74.3 / 3.11 | 56.5 / 2.82 | no (full and IS CAGR lower; Sharpe higher everywhere) |
| overlays x1.5 while VXN > 25 | 64.1 / 2.96 | 76.1 / 3.10 | 49.8 / 2.79 | no |
| overlays x0.5 while VXN > 30 | 70.6 / 2.93 | 80.7 / 3.11 | 58.4 / 2.70 | no (OOS Sharpe, DD -15.0) |
| per-leg off while QQQ < 200d (greedy) | no leg gains | | | no |

Verdict: no condition switch beats the main strategy on both measures.
- The IS fit wants the stack guard off, but OOS confirms the guard: Sharpe 2.80 with it, 2.67 without. Keep it.
- Halving the overlays below the 200-day is the only Sharpe-only improvement (+0.01 to +0.02 everywhere), at -1 CAGR point. Not adopted.
