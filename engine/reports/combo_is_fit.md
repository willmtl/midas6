# All search overlays, weights fit IS 2020-23, judged OOS 2024+ — small real gain, Sharpe 4 not reached

Script: `engine/experiments/swing_wheel/combo_is_fit.py`. Streams (excess over bills): RSI2 overlay, short QQQ (futures-style),
6 ATM-offering short cells (20%/yr borrow), ETF-residual reversal L=10. Shell shorts excluded. Weights 0-1, coordinate ascent
on a 0.05 grid maximising IS stack+overlay excess Sharpe.

| stream | IS ex Sharpe | OOS ex Sharpe | corr to stack (IS) |
|---|---|---|---|
| rsi2 | 0.76 | 1.12 | 0.07 |
| short QQQ | -0.70 | -0.71 | -0.38 |
| atm short all/5, all/21, all/63 | -0.55, -0.31, -0.16 | 0.05, 0.54, -0.53 | -0.14, -0.20, -0.22 |
| atm short small/5, small/21, small/63 | -0.90, 0.40, -0.23 | -0.43, 0.51, 0.24 | -0.08, -0.13, -0.21 |
| etf resid L10 | -0.94 | -0.85 | -0.04 |

IS-fit weights: rsi2 1.0, atm short all/63 0.05, atm short small/21 0.10.

| | all ex / raw | IS ex / raw | OOS ex / raw |
|---|---|---|---|
| stack | 2.18 / 2.36 | 2.41 / 2.53 | 1.91 / 2.17 |
| stack + IS-fit overlays | 2.39 / 2.57 | 2.60 / 2.72 | 2.16 / 2.40 |

Combo CAGR 51.18%, maxDD -11.33% (all). OOS holds the gain (+0.25 ex), driven by the RSI2 overlay at full weight (an overlay on
top of the stack = extra gross exposure, not the carve-out). IS Sharpe needs x1.54 to reach 4.
