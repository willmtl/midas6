# RSI(2) short side on the live 15 ETFs (`swing_wheel/rsi2_short.py`)
Short 1/15 per ETF when RSI(2) > 90, cover on close < SMA5; 5 bp a side, 0.5%/yr borrow. Excess over bills (BIL), stack 2019+.

| stream | ex all | IS | OOS | %/yr | corr stack | worst month |
|---|---|---|---|---|---|---|
| long (live control) | 0.92 | 0.76 | 1.13 | 3.36 | 0.16 | -2.57% |
| short, below SMA200 | 0.01 | 0.31 | -1.38 | 0.05 | -0.15 | -2.73% |
| short, any trend | -0.40 | -0.18 | -0.94 | -2.16 | -0.17 | -4.02% |

| blend | ex all | IS | OOS |
|---|---|---|---|
| stack | 2.19 | 2.42 | 1.91 |
| stack + long | 2.26 | 2.49 | 2.01 |
| stack + long + short < SMA200 | 2.29 | 2.60 | 1.92 |
| stack + short < SMA200 | 2.21 | 2.54 | 1.83 |
| stack + long + short any | 2.15 | 2.40 | 1.86 |

REFUTED. Overbought ETFs keep rising; the short side loses OOS and its small IS gain is noise (best-3-month share 14.10 of a ~0 total).
