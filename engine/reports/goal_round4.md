# Goal round 4: volatility-targeted stack (2026-12-26)

Script: `engine/experiments/swing_wheel/goal_round4.py`. Raw output: `goal_round4.txt`.
- Stack x min(1, target / its own realized vol over L days, to the prior close); the rest sits in bills. Never above 1x.
- Grid: L 10 / 20 / 60 x target 20-60%, with and without the main's 5d-vol guard on top.
- Weights refit (bound 1), no margin.
- The unguarded stack's 20d realized vol: median 12%, p90 24%.

Result: **0 of 30 pass**, under either the goal rule or the strict rule.

| family | full | OOS | ex best 10 |
|---|---|---|---|
| vol target, no guard (any L, target) | 68.6-72.2 / 2.91-2.94 | 53.9-57.6 / 2.65-2.73 | 2.65-2.68 |
| vol target + guard, target 20% | 62.9-64.0 / 2.97-2.99 | 51.9-53.2 / 2.80-2.85 | 2.71-2.74 |
| vol target + guard, target >= 40% | about the main (the target rarely binds) | | |
| main | 67.3 / 2.97 | 55.3 / 2.80 | 2.71 |

Verdict: **refuted.**
- Without the guard: more CAGR, less Sharpe, the same trade-off as round 1's "guard off".
- With a tight target and the guard: higher Sharpe (OOS up to 2.85), but CAGR drops 3-4 points.
- Every candidate lands at IS Sharpe 3.10, because the objective spends any Sharpe gain on IS CAGR. Round 5 turns the objective around.
