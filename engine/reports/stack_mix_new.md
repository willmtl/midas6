
**New stack + 4%-day swing sleeve + shell short book (2026-12-22): Sharpe 2.8-3.1, OOS 2.5-2.8** (`engine/experiments/swing_wheel/stack_mix_new.py`;
user: "we havent mixed our 4% technique and other tchnique in there"). Same blend as stack_sleeve_shells.py, on the new stack
(expiry-day roll rule, calendars only when VIX > 13, `engine/.cache/stack_vix13.csv`). Sleeve: 4%-day pullback10 trades, 5 x 6%,
funded from the stack while open. Shells: auditor_scan shell shorts, $5+, SPY hedged, 2% a trade (trades copied from
rotation-ckl-366d). shortcut: daily rebalance; bars pinned to the 2026-12-20 cache (EODHD 402). CAGR / Sharpe / DD, full | IS 2020-23 | OOS 2024+:

| row | c3 a1 m1 VIX>13 (live sizes) | c6 a1.5 m2 VIX>13 |
|---|---|---|
| stack alone | 46.4 / 2.37 / -9.2 \| 48.6 / 2.48 \| 43.6 / 2.23 | 57.9 / 2.51 / -12.0 \| 59.8 / 2.61 \| 55.4 / 2.39 |
| + sleeve | 49.5 / 2.47 / -9.8 \| 52.8 / 2.57 \| 45.3 / 2.33 | 60.7 / 2.66 / -12.0 \| 63.9 / 2.79 \| 56.7 / 2.50 |
| + sleeve + shells 20%, fee 0% | 48.5 / 2.85 / -7.6 \| 55.5 / 3.08 \| 40.0 / 2.53 | 57.5 / 3.02 / -8.8 \| 64.6 / 3.27 \| 48.9 / 2.68 |
| + sleeve + shells 30%, fee 0% | 47.9 / 2.96 / -8.0 \| 56.7 / 3.19 \| 37.4 / 2.64 | 55.8 / 3.13 / -9.5 \| 64.7 / 3.37 \| 45.0 / 2.79 |
| + sleeve + shells 20%, fee 20% | 46.9 / 2.76 / -7.6 \| 53.1 / 2.97 \| 39.2 / 2.49 | 55.8 / 2.94 / -9.4 \| 62.0 / 3.16 \| 48.0 / 2.65 |
| + sleeve + shells 30%, fee 20% | 45.4 / 2.82 / -8.4 \| 53.0 / 3.01 \| 36.2 / 2.56 | 53.1 / 3.00 / -10.4 \| 60.8 / 3.20 \| 43.7 / 2.72 |

- Correlation to the stack: sleeve 0.29 (live sizes) / 0.15 (c6), shells 0.04 / 0.03.
- 30% shells fee 20% by year, live sizes: 2020 51.6, 2021 39.8, 2022 70.4, 2023 41.2, 2024 9.5, 2025 45.2, 2026 56.6;
  c6 a1.5 m2: 60.9, 32.8, 101.4, 43.4, 7.0, 56.9, 74.1. Every year positive; 2024 weakest.
- The shells lift Sharpe and cut DD but cost CAGR OOS (-6 to -12 pts): the shell book is weaker in 2024+ than 2020-23.
- The sleeve adds +0.10 to +0.15 Sharpe and +3 CAGR, IS and OOS.
Verdict: the mix restores Sharpe ~3 on the new stack (c6 a1.5 m2 + sleeve + shells 30% fee 20%: 53.1 / 3.00 / -10.4, OOS 2.72);
live sizes 45.4 / 2.82 / -8.4 (OOS 2.56). Open risks: the shell book (fewer, weaker trades 2024+) and its borrow fee (0-20% tested).
