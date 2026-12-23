# SPY / IWM wheel at 15:50 quotes vs stack (2026-12-22)

Script: `engine/experiments/swing_wheel/etf_wheels_1550.py` (etf_wheels.py, chain_at 15:50, down+intra calls, roll, pd 0.20, 7 DTE). Run via `_run_cached.py`.
CAGR / Sharpe / MaxDD: full 2020-03+ | IS 2020-23 | OOS 2024+

| series | full | IS | OOS | corr vs stack |
|---|---|---|---|---|
| stack | 44.90 / 2.36 / -10.98 | 46.77 / 2.53 / -7.27 | 42.52 / 2.17 / -9.19 | |
| SPY wheel | 14.55 / 0.83 / -24.16 | 14.06 / 0.75 / -24.16 | 15.18 / 0.99 / -18.21 | 0.43 |
| stack 80 + SPY 20 | 38.57 / 2.25 / -9.17 | 39.93 / 2.36 / -6.63 | 36.83 / 2.11 / -8.02 | |
| stack 70 + SPY 30 | 35.47 / 2.14 / -8.38 | 36.60 / 2.21 / -6.78 | 34.01 / 2.05 / -8.38 | |
| stack 50 + SPY 50 | 29.33 / 1.82 / -10.50 | 30.02 / 1.80 / -8.74 | 28.45 / 1.85 / -10.50 | |
| IWM wheel | 11.17 / 0.76 / -23.95 | 11.81 / 0.72 / -23.95 | 10.35 / 0.87 / -18.45 | 0.28 |
| stack 80 + IWM 20 | 37.79 / 2.33 / -9.16 | 39.39 / 2.46 / -6.74 | 35.75 / 2.16 / -7.40 | |
| stack 70 + IWM 30 | 34.32 / 2.26 / -8.24 | 35.81 / 2.36 / -7.34 | 32.42 / 2.14 / -7.53 | |
| stack 50 + IWM 50 | 27.50 / 1.97 / -12.17 | 28.76 / 1.98 / -12.17 | 25.89 / 1.98 / -8.36 | |

Verdict: refuted. Both wheels ~0.8 Sharpe, corr 0.28-0.43; every blend lowers Sharpe in IS and OOS and cuts CAGR. Only gain: lower MaxDD (IWM 20%: -9.16 vs -10.98). Sharpe 4 path via more wheel underlyings closed.
Caveat: data through 2026-12-16 (EODHD 402, hand-copied bars missing 12-21).
