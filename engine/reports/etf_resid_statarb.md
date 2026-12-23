# ETF-residual stat arb (Avellaneda-Lee style) — REFUTED

Script: `engine/experiments/swing_wheel/etf_resid_statarb.py`. Sharpe-4 search, untested idea #2 from the subagent sweep.

14 ETFs (QQQ, XLU, XLP, XLV, IWM, DIA, XLK, XLF, XLI, XLB, XLY, XLE, EFA, EEM), residual vs SPY with rolling 60-day beta.
Cross-sectional reversal of the last L days' residual, gross 1, dollar- and SPY-beta-neutral, 5 bp/side.

| L | alone CAGR/Sharpe/DD (all) | ex-bills Sharpe IS / OOS | corr to stack | gross Sharpe (no cost) IS / OOS | cost %/yr |
|---|---|---|---|---|---|
| 1 | -19.39 / -2.91 / -81.07 | -2.99 / -4.14 | 0.07 | -0.62 / -0.25 | 17.5 |
| 3 | -10.26 / -1.41 / -56.67 | -1.14 / -3.28 | 0.06 | 0.32 / -0.86 | 10.2 |
| 5 | -8.76 / -1.15 / -54.82 | -1.26 / -2.13 | — | -0.11 / -0.13 | 8.0 |
| 10 | -4.82 / -0.60 / -35.43 | — / -0.83 | -0.01 | -0.15 / 0.79 | 5.7 |
| 21 | — | — | — | -0.52 / 0.24 | 3.9 |

Momentum (sign flipped) net of cost: Sharpe -1.78 / -1.28 / -0.90 / -0.88 / -0.22 for L = 1 / 3 / 5 / 10 / 21.

Verdict: no gross edge in either direction (|gross Sharpe| ≤ 0.8, sign flips IS vs OOS); costs make every variant negative.
Every stack blend is below the stack's 2.36. Sector-ETF residuals are too few and too index-like for the single-stock effect.
