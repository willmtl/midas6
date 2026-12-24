# Sharpe-3 round 40: per-leg sizing of the live stack inside p4 (half-Kelly, mean-variance, inverse vol) (2026-12-24)

Script: `backend/sharpe3_round40.py`. Legs: `engine/experiments/ttt_stack_legs.py` (cached QQQ chains, run through `_run_cached.py`) writes
`engine/.cache/studies/ttt_stack_legs.parquet`: wheel, A (held-shares put spread), D (3x weekly double calendar), H (monthly put spread), adj, mgn (costs, kept at 1).
p4 = stack (weight 1) + sleeves, so the test swaps the stack for a reweighted sum of legs: p4' = p4 - stack + legs. Weights are fit on IS, then scaled so the new stack has the IS vol of the live one. Then the round-33 turbulence gate and + .5 earnings yield (EY).

Fixes needed to build the legs (both committed):
- `wheel_ideas_batch6.dcal_weeks`: skip a week whose expiry session has no QQQ close (chain cache ends 2026-12-23, closes a day earlier; it raised KeyError).
- `ttt_stack_legs.py`: it sends the stack's writes to /dev/null, but the stack now writes atomically, so `os.replace` of the missing `.tmp` failed; `os.replace` is a no-op during the build.

The sum of legs tracks `_stack_equity.csv` at corr .95 (IS 2.44 vs 2.57, OOS 2.27 vs 2.20), so the reference here is the live legs at weight 1, not round 33's 3.22 / 2.88.

| leg | IS | OOS | IS vol |
|---|---|---|---|
| wheel | 1.73 | 1.83 | .19 |
| A held-shares put spread | 1.78 | 1.71 | .03 |
| D double calendar | 0.95 | 1.41 | .04 |
| H monthly put spread | 0.37 | -0.43 | .07 |

H is a hedge (corr -.54 with the wheel); its standalone OOS Sharpe is negative.

| leg weights (+ turbulence + .5 EY) | stack IS | stack OOS | IS | OOS | OOS no-10-best |
|---|---|---|---|---|---|
| live, all legs 1 (reference) | 2.44 | 2.27 | 2.98 | 2.91 | 2.50 |
| half-Kelly, diagonal | 2.33 | 2.13 | 2.86 | 2.74 | 2.30 |
| half-Kelly, 50% shrunk to live | 2.44 | 2.23 | 2.95 | 2.85 | 2.43 |
| mean-variance, full covariance (best IS) | 2.76 | 2.26 | 3.36 | 2.89 | 2.46 |
| mean-variance, 50% shrunk | 2.68 | 2.31 | 3.23 | 2.95 | 2.53 |
| inverse vol | 2.67 | 2.28 | 3.30 | 2.89 | 2.46 |
| inverse vol, 50% shrunk | 2.65 | 2.33 | 3.21 | 2.97 | 2.55 |

Equal risk contribution did not converge (the hedge leg's negative covariance makes risk contributions negative); inverse vol is its diagonal version.
Kelly on the whole portfolio is leverage only and leaves Sharpe unchanged; per leg, the diagonal half-Kelly overweights the small, high-Sharpe put-spread leg and loses OOS.

Verdict: refuted. The IS pick (mean-variance, IS 3.36) scores OOS 2.89, below live weights (2.91). The 50% shrunk variants gain at most .06 OOS, which is within noise, and IS ranks them below the unshrunk ones. Backlog 13 and 14 closed.
