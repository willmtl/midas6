# Deflated Sharpe of the main strategy (2026-12-26)

Source: kairoship X post "20 quant concepts" (2026-12-25), card 2 (Sharpe ratio: short track records inflate it; Deflated
Sharpe, Bailey & López de Prado). Most of the other 19 cards were already covered in the repo. This one was checked because
the main strategy's weights came out of many sweeps and goal-loop rounds.

Script: `experiments/dsr/dsr_main.py` (reuses the `bills_fix_rescore.py` setup, daily excess over DTB3, after cost). Output:
`dsr_main.txt`. Null: trial Sharpes are pure noise (variance 1/T). Hurdle = expected max Sharpe of N such trials. Skew and kurtosis
correction as in the paper. N = 1191 is the count of `## ` entries in RESEARCH_LOG.md, a floor on whole-repo trials. N = 10000
allows for the weight grids and refits.

DSR = probability that the true Sharpe is above the hurdle. Columns are N = 10 / 100 / 1191 / 10000.

| series | part | Sharpe | DSR N10 | N100 | N1191 | N10000 |
|---|---|---|---|---|---|---|
| main (adopted, gate x0.5 after VIX/VIX3M > 1.05) | full 2020+ | 2.85 | 1.000 | 1.000 | 1.000 | 1.000 |
| | IS 2020-23 | 3.02 | 1.000 | 1.000 | 0.996 | 0.983 |
| | OOS 2024+ | 2.61 | 0.998 | 0.974 | 0.881 | 0.736 |
| plain main mix (W0) | full | 2.83 | 1.000 | 1.000 | 1.000 | 1.000 |
| | OOS | 2.57 | 0.997 | 0.968 | 0.864 | 0.709 |
| stack only | full | 2.37 | 1.000 | 1.000 | 0.998 | 0.989 |
| | OOS | 2.12 | 0.980 | 0.866 | 0.636 | 0.420 |

Hurdles: full sample (T 1714) 0.60 / 0.97 / 1.27 / 1.48. OOS only (T 749) 0.91 / 1.47 / 1.92 / 2.24.

## Verdict
- Full sample: the main strategy clears the hurdle at every N (Sharpe 2.85 against 1.48 at N = 10000).
- OOS alone is the weak spot: 0.88 at N = 1191 and 0.74 at N = 10000 (plain mix 0.86 / 0.71). The stack on its own fails OOS at N >= 1191 (0.64 / 0.42).
  Its 2024+ Sharpe of 2.12 is within reach of the best of ~1000 noise trials over 3 years.
- The overlays lift OOS from coin-flip (stack 0.42) to 0.74, but no OOS series reaches 0.95 at N >= 1191. 2024+ alone (3 years)
  cannot prove the edge once the repo's search is counted; the case rests on the full sample.
- Limits: daily returns are serially independent in the formula. Trials in the repo are correlated, so the effective N is
  smaller than the raw count and these hurdles are conservative. The "OOS" period was also looked at during goal-loop rounds,
  so it is not clean OOS.
- No change to the live plan. Keep testing new ideas against the full-sample hurdle (≈1.5 at N = 10000), not a bare Sharpe > 1.
