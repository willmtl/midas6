# Stock-level short interest (FINRA) as a cross-section signal

Script `engine/experiments/stock_short_interest.py`; output `stock_short_interest.txt`. 214 reports 2018-01..2026-11, ~2,179 names/report. Excess = name return minus universe median, entry next open after publication, 2 bp a side.

## Results (next-20 excess, median)
- % shorted quintiles: Q0 +0.23, Q1 +0.24, Q2 +0.04, Q3 -0.17, **Q4 -0.70** (IS -0.63, OOS -0.81); next 60: Q4 -2.08. Shuffle 95% band +-0.04. Monotonic, stable IS/OOS.
- Absolute buckets: 20%+ shorted -1.70 (60-session -4.70); crowded + rising -0.90.
- Buy side is thin: least-shorted quintile portfolio minus universe +0.26 median but mean -0.06; universe ex top quintile +0.09/month (IS +0.05, OOS +0.19).
- Days to cover, change in short shares: weak, same sign (high = worse).
- Buyback authorizations (665 events, day-after open->close): high % shorted +0.65 vs low +0.17 (shuffle p 0.04); short interest rising +0.46 vs falling +0.17 (p 0.14).
- Wheel stack by QQQ short-interest change: no difference (p 0.79).

## Verdict
Heavily shorted names underperform (avoid list, consistent IS/OOS, robust to ex-top-5%). Buy-only use: exclude top-quintile % shorted names from long stock picks (+0.1%/month, small). Buyback trades: prefer high-short-interest names (p 0.04, paper-track). No wheel effect.
