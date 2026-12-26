# Goal round 8: full-period Sharpe 3+ without leverage or margin

> **Stale bills (found 2026-12-26 after this round):** these runs used the old ~0% bills; on real excess returns main is 69.8% / 2.85, so every Sharpe below is ~0.14 too high. See goal_round9.md.

User 2026-12-26: "keep iterating until you reach 3+ sharpe without leverage or margin". Script
`engine/experiments/swing_wheel/goal_round8.py`, raw output `goal_round8.txt`. Baseline = main (idle-capital-to-stack mix)
with overlays x0.5 after VIX / VIX3M > 1.05: 69.2% / Sharpe 2.99, DD -13.0%, IS 79.0 / 3.10, OOS 57.4 / 2.84, ex best 10 days 2.73.
No margin everywhere: overlay capital use above equity is cut pro rata; GLD is funded from equity, (1 - h) x mix + h x GLD.

## 1. The two leads from goal_rotation.md, re-checked for hidden margin
- Bigger shares leg (4% rule + 3%-day swing): goal_rotation_shares.py clipped the leg's capital use at 1 while scaling its
  returns x1.5. With use counted honestly: x1.25 69.2/3.00, x1.5 69.3/2.99, x2 67.9/3.00. Gain gone: **refuted**.
- GLD sleeve: goal_rotation.py added it on top of a fully used account (= margin). Funded from equity: 10% gives Sharpe 3.02
  but CAGR 62.9% (OOS 2.91, ex10 2.76). Sharpe up, CAGR down.

## 2. The real lever: the refit's Sharpe floor
The weight refit maximises IS CAGR subject to IS Sharpe >= 3.1, so the full-period Sharpe always lands near 3.0. Raising the
floor trades CAGR for Sharpe (shares x1, weights refit, VIX gate):

| floor | full CAGR / Sharpe / DD | IS | OOS | ex10 | + GLD 10% funded: full / OOS / ex10 / DD |
|---|---|---|---|---|---|
| 3.1 (main) | 69.2 / 2.99 / -13.0 | 79.0 / 3.10 | 57.4 / 2.84 | 2.73 | 62.9 / 3.02, 2.91, 2.76, -10.9 |
| 3.2 | 65.5 / 3.07 / -11.9 | 73.1 / 3.20 | 56.2 / 2.90 | 2.82 | 59.7 / 3.10, 2.97, 2.85, -9.9 |
| **3.3** | 61.5 / 3.14 / -10.8 | 67.6 / 3.30 | 53.9 / 2.93 | 2.90 | **56.1 / 3.17, 3.00, 2.92, -8.9** |
| 3.4 | 54.2 / 3.20 / -9.5 | 58.6 / 3.40 | 48.7 / 2.94 | 2.96 | 49.8 / 3.22, 3.01, 2.98, -7.7 |
| 3.6 | 40.3 / 3.26 / -7.3 | 44.2 / 3.60 | 35.5 / 2.85 | 3.04 | 37.5 / 3.27, 2.92, 3.05, -6.2 |

Floor 3.3 weights (main column order): .70 .16 0 .02 0 0 .12 .14 .40 (main .86 .24 0 .04 0 0 .20 .20 .44). GLD 20% is worse than 10% at every floor.

## Verdict
- **Goal reached**: floor 3.3 + GLD 10% funded from equity = 56.1% CAGR, full Sharpe 3.17, OOS Sharpe 3.00, ex best 10 days 2.92,
  DD -8.9%, unlevered, no margin.
- Price: -13 points of CAGR against main (69.2%). It is a lower-risk point on the same frontier, not a new edge.
- Tails / overfit check: OOS Sharpe rises only 2.84 -> 2.93 while IS rises 3.10 -> 3.30, so most of the IS gain is fit; the OOS gain
  is small but holds at every floor 3.2-3.4. Weak years stay weak (2021 Sharpe 1.66, 2024 1.68). Floor 3.6 overshoots (OOS 2.85).
- Not checked: per-trade drop-best on the new weights, bootstrap vs main (CAGR is lower, so the goal/strict rules fail by design).
