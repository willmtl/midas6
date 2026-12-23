# BTC cash-and-carry (`engine/experiments/swing_wheel/btc_basis.py`, output engine/.cache/btc_basis.txt)

Long spot BTC, short CME front-month futures. Proxy: spot minus BITO (futures ETF, earns bills, 0.95%/yr fee), excess =
spot - BITO - 0.95%/yr - 0.5%/yr roll drag. Spot = Yahoo BTC-USD (00:00 UTC close vs the 16:00 ET ETF close) to 2023,
IBIT (same close, clean) 2024+. yfinance total-return closes. Window 2021-10 to 2026-12.

| window | ex %/yr | vol % | Sharpe |
|---|---|---|---|
| all | -3.41 | 16.87 | -0.20 |
| IS 2021-23 (noisy: 4h clock gap) | -11.82 | 25.62 | -0.46 |
| OOS 2024+ (IBIT vs BITO, clean) | 2.87 | 2.70 | 1.06 |

By year %: 2021 -5.42, 2022 -13.21, 2023 -1.68, 2024 5.31, 2025 1.82, 2026 -0.53 (carry shrinking as the basis closed).
Corr to stack -0.05. Stack + k x (ex Sharpe all / IS / OOS; stack on the same window 1.95 / 2.46 / 1.68):
0.5x 1.67 / 1.56 / 1.75; 1x 1.23 / 0.79 / 1.81; 2x 0.67 / 0.20 / 1.90; 4x 0.26 / -0.13 / 1.97 (maxDD -69.68%).
The IS leg is dominated by the clock-gap noise, so only OOS is trustworthy: Sharpe 1.06 and fading, far under the 3.21
needed. A first run charged 2 bp/day roll (5%/yr), corrected to 0.5%/yr. CME margin (~40-50% of notional) not modelled.
Verdict: REFUTED for Sharpe 4.
