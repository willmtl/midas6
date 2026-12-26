# Goal round 10: BTC sleeves vol-targeted (real bills)

User 2026-12-26: Sharpe 3+ without leverage or margin, without lowering return, "keep searching new streams". Script
`engine/experiments/swing_wheel/goal_round10.py`, raw `goal_round10.txt`. Baseline main + VIX gate 69.8% / 2.85, OOS 58.2 / 2.61.
Both BTC sleeves scaled by min(1, target / BTC 20-held-day realized vol, prior day); freed capital to the stack. BTC vol median 46%
(p10 34%, p90 64%).

| target | mean scale | main weights: full CAGR / Sharpe, OOS Sharpe, ex10 | "keep return" refit: full CAGR / Sharpe |
|---|---|---|---|
| none | 1.00 | 69.8 / 2.85, 2.61, 2.58 | 69.8 / 2.85 |
| 40% | 0.77 | 65.5 / 2.86, 2.62, 2.60 | 69.6 / 2.76 |
| 50% | 0.88 | 67.2 / 2.86, 2.62, 2.59 | see .txt (< 2.85) |
| 80% | 0.98 | 69.3 / 2.85, 2.61, 2.59 | 69.5 / 2.85 |

## Verdict
**Refuted.** Vol targeting moves along the same frontier (+0.01 Sharpe for -4 points of CAGR); refitting to win the return back
lowers Sharpe. Main-objective refits land at 65.8 / 2.91 with or without it. BTC vol clustering adds nothing the 5d-vol guard and
VIX gate do not already take.
