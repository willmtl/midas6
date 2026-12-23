# RSI(2) dip-buy on single stocks (`engine/experiments/swing_wheel/rsi2_stocks.py`, output engine/.cache/rsi2_stocks.txt)

stock_factors.py point-in-time universe (top 500 US stocks by dollar volume each January, delisted included; 4973
ticker-years, 2017-2026). Live rule (RSI(2) < 10 above SMA200, exit close > SMA5), 1/15 per name, scaled down past 15
names (never > 100%), 10 bp a side. Ex = excess over bills Sharpe all / IS / OOS.

| | ex Sharpe | notes |
|---|---|---|
| stock RSI2 alone | -0.04 / -0.04 / -0.04 | 1.58%/yr, maxDD -41.35%, avg invested 81%, corr to stack 0.28 |
| stack + 0.5x | 1.58 / 1.76 / 1.37 | |
| stack + 1x | 1.11 / 1.21 / 0.99 | |
| stack + 2x | 0.65 / 0.69 / 0.59 | |
| stack | 2.19 / 2.42 / 1.92 | |

By year %: 2020 +32.05, 2021 -10.16, 2022 -24.48, 2023 +3.93, 2024 +12.54, 2025 +7.47, 2026 -10.65. Worst month -13.69%;
best 3 months = 3.65x the total. With 500 names some dip almost every day, so the book is ~81% long stocks: market beta, no
edge. Verdict: REFUTED. A first run without _run_cached timed out refetching bars.
