**Live stack + 4%-day swing sleeve + RSI(2) carve-out (+ shells), 2026-12-23** (`engine/experiments/swing_wheel/stack_rsi2_mix.py`;
added to `reports/stack_strategy.html` section 5c). Stack "A+3D take 4x, wait"; sleeve as stack_mix_new.py (pullback10, 5 slots,
30% while open); RSI(2) as rsi2_live.py (15 ETFs, 1/15 each, 5 bp a side); both funded from the stack. Daily rebalance (shortcut).
CAGR / Sharpe / DD.

| row | all | IS 2020-23 | OOS 2024+ |
|---|---|---|---|
| stack alone | 44.90 / 2.36 / -10.98 | 46.77 / 2.53 / -7.27 | 42.52 / 2.17 / -9.19 |
| + 4% sleeve | 47.89 / 2.45 / -10.98 | 50.86 / 2.59 / -6.99 | 44.14 / 2.27 / -9.19 |
| + RSI(2) carve-out | 43.93 / 2.42 / -9.97 | 47.01 / 2.60 / -6.62 | 40.03 / 2.20 / -8.70 |
| + 4% sleeve + RSI(2) | 46.87 / 2.49 / -9.97 | 51.09 / 2.64 / -6.57 | 41.58 / 2.30 / -8.85 |
| + sleeve + RSI(2) + shells 30%, fee 20% | 43.62 / 2.83 / -7.86 | 51.81 / 3.05 / -7.86 | 33.67 / 2.53 / -7.61 |

Corr stack/sleeve 0.30, stack/RSI2 0.14, sleeve/RSI2 0.07; RSI2 12% invested on average; stack weight < 0.5 on 7.8% of days.
By year (sleeve + RSI2): 2020 87.9, 2021 19.5, 2022 68.8, 2023 33.2, 2024 4.5, 2025 57.4, 2026 70.0.
Best without shells: sleeve + RSI(2) 2.49 (OOS 2.30), +0.13 Sharpe over the stack, +2 CAGR all, -0.9 CAGR OOS.
