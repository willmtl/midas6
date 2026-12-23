# Simple stack: c0 a1 m1 (no calendar, no shells) + add-ons

Script: `engine/experiments/swing_wheel/stack_c0_simple.py`. P = 2020-03+, IS = 2020-03..2023, OOS = 2024+. Raw Sharpe; overlays charged DTB3+1.5%.

| Variant | All CAGR/Sh/DD | IS | OOS | w/o best 10 |
|---|---|---|---|---|
| c0 alone | 39.3/2.14/-9.3 | 42.7/2.29 | 34.8/1.95 | 1.80 |
| + 4% sleeve (6%/slot) | 42.5/2.26/-9.9 | 47.2/2.40 | 36.8/2.06 | 1.94 |
| + sleeve on margin | 45.1/2.15/-10.5 | 50.3/2.26 | 38.6/2.00 | 1.81 |
| + sleeve 12%/3% by QQQ 200d | 44.7/2.34/-10.6 | 49.6/2.50 | 38.6/2.12 | 2.03 |
| regime sleeve + BTC 0.1 | 50.5/2.47/-11.7 | 58.8/2.72 | 40.4/2.13 | 2.17 |
| regime sleeve + flagship 0.1 | 53.9/2.48/-10.6 | 58.6/2.59 | 48.0/2.32 | 2.19 |
| regime sleeve + flagship 0.1 + BTC 0.1 | 60.0/2.59/-11.8 | 68.3/2.78 | 49.9/2.33 | 2.31 |
| regime sleeve + flagship 0.2 + BTC 0.1 | 69.9/2.60/-11.9 | 78.1/2.74 | 59.8/2.41 | 2.33 |
| regime sleeve + flagship 0.2 + BTC 0.2 | 76.3/2.61/-13.2 | 88.5/2.79 | 61.7/2.36 | 2.33 |

Findings:
- Regime slot sizing (12%/3%) beats flat 6%: +0.08 Sharpe all, OOS 2.06 -> 2.12, cheap rule.
- Flagship is the add-on that holds OOS (+0.2); BTC lifts IS (+0.2) but OOS barely (+0.01).
- Best simple: regime sleeve + flagship 0.2 + BTC 0.1 = 2.60 all / 2.41 OOS, DD -11.9; tails clean (w/o best 10 = 2.33), by year 3.5 2.0 2.3 3.9 1.1 2.5 3.6.
- Versus full mix (calendar + shells) 3.01 / OOS 2.60: simple stack gives up ~0.4 all, ~0.2 OOS, with no calendar fill risk and no shells.
