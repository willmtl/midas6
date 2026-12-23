# combo_all: every 2026-12-23 stream, IS-fit weights (`engine/experiments/swing_wheel/combo_all.py`)

Streams: combo_is_fit.py's 9 (RSI2, short QQQ, 6 ATM-short cells, ETF resid L10) plus FX carry, CEF discount (L/S quintile,
long cheap quintile, L/S z±1), ETF trend 252/126/63, short VXX filtered (VIX < 50d avg and < VIX3M). All as excess over bills.
Weights 0..1 on a 0.05 grid, coordinate ascent on IS (to 2023) ex Sharpe only.

New streams alone (ex Sharpe, corr to stack IS):

| stream | IS | OOS | corr |
|---|---|---|---|
| fx carry | -0.04 | 0.83 | 0.02 |
| cef L/S quintile | 2.03 | -0.24 | 0.17 |
| cef long cheap q | 0.56 | 0.44 | 0.34 |
| cef L/S z±1 | 1.75 | -0.88 | 0.05 |
| etf trend 252 | 0.21 | 0.05 | -0.11 |
| etf trend 126 | 0.52 | -0.68 | -0.21 |
| etf trend 63 | 0.02 | -0.70 | -0.20 |
| vix short filt | 0.55 | -0.39 | 0.06 |

IS-fit weights: rsi2 1.0, atm all/63 0.05, atm small/21 0.10, cef L/S quintile 0.65, cef L/S z±1 0.50, etf trend 126 0.30, vix short filt 0.05.

| | all ex / raw | IS ex / raw | OOS ex / raw |
|---|---|---|---|
| stack | 2.18 / 2.36 | 2.41 / 2.53 | 1.91 / 2.17 |
| stack + fit | 2.45 / 2.59 | 3.26 / 3.35 | 1.41 / 1.61 |

CAGR 68.50%, maxDD -15.68%. Verdict: REFUTED, textbook overfit. The fit loads the streams that won IS (CEF L/S, trend 126)
and all of them lose OOS; OOS falls below both the stack (1.91) and combo_is_fit (2.16). Adding weak streams does not help.
