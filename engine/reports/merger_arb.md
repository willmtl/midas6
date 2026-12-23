# Merger arb (long target after 8-K 'definitive agreement to be acquired') vs live stack (2026-12-23): REFUTED

Script: `engine/experiments/swing_wheel/merger_arb.py` (buyback_8k EDGAR full-text, next-open entry, hold 5/21/63, all / small cells). CAGR/Sharpe/MaxDD | IS 2020-23 | OOS 2024+, ex = excess-of-bills Sharpe.

```
"definitive agreement to be acquired" events 179
  ('all', 5)     alone  -2.51/-1.03/-18.21 ex -2.23 |  -2.74/-1.13/-11.23 ex -1.90 |  -2.21/-0.90/ -9.28 ex -2.65 corr  0.08
     stack+0.2x         43.33/ 2.29/-11.02 ex  2.11 |  45.40/ 2.46/ -7.68 ex  2.34 |  40.68/ 2.09/ -9.25 ex  1.83
     stack+0.4x         41.76/ 2.21/-11.05 ex  2.03 |  44.05/ 2.39/ -8.10 ex  2.27 |  38.86/ 2.00/ -9.66 ex  1.75
  ('all', 21)    alone  -0.87/-0.14/-14.87 ex -0.70 |  -3.47/-0.62/-14.02 ex -0.96 |   2.59/ 0.54/ -7.85 ex -0.32 corr  0.23
     stack+0.2x         43.78/ 2.28/-11.02 ex  2.10 |  45.16/ 2.41/ -8.10 ex  2.29 |  42.02/ 2.12/ -9.18 ex  1.87
     stack+0.4x         42.66/ 2.19/-11.05 ex  2.02 |  43.56/ 2.29/ -8.93 ex  2.18 |  41.50/ 2.07/ -9.18 ex  1.82
  ('all', 63)    alone   2.28/ 0.30/-14.54 ex -0.03 |  -1.13/-0.08/-14.54 ex -0.29 |   6.88/ 0.83/ -8.04 ex  0.32 corr  0.29
     stack+0.2x         44.68/ 2.27/-11.06 ex  2.10 |  45.84/ 2.39/ -9.11 ex  2.27 |  43.19/ 2.14/ -9.12 ex  1.89
     stack+0.4x         44.41/ 2.17/-11.14 ex  2.01 |  44.88/ 2.24/-10.93 ex  2.13 |  43.81/ 2.09/ -9.08 ex  1.86
  ('small', 5)   alone  -1.21/-0.74/ -9.18 ex -2.54 |  -2.06/-1.06/ -8.70 ex -2.03 |  -0.10/-0.09/ -1.58 ex -4.07 corr  0.10
     stack+0.2x         43.70/ 2.30/-11.02 ex  2.13 |  45.60/ 2.47/ -7.34 ex  2.35 |  41.28/ 2.11/ -9.24 ex  1.86
     stack+0.4x         42.51/ 2.25/-11.05 ex  2.07 |  44.44/ 2.41/ -7.41 ex  2.29 |  40.05/ 2.06/ -9.51 ex  1.81
  ('small', 21)  alone  -0.82/-0.19/ -9.34 ex -0.95 |  -1.92/-0.39/ -9.34 ex -0.78 |   0.63/ 0.29/ -4.68 ex -1.61 corr  0.19
     stack+0.2x         43.81/ 2.29/-11.02 ex  2.11 |  45.62/ 2.44/ -7.44 ex  2.32 |  41.49/ 2.12/ -9.25 ex  1.87
     stack+0.4x         42.71/ 2.22/-11.05 ex  2.05 |  44.48/ 2.34/ -7.62 ex  2.23 |  40.46/ 2.07/ -9.31 ex  1.82
  ('small', 63)  alone   1.01/ 0.20/ -9.34 ex -0.29 |   0.32/ 0.08/ -9.34 ex -0.21 |   1.91/ 0.38/ -6.91 ex -0.41 corr  0.23
     stack+0.2x         44.33/ 2.29/-11.05 ex  2.12 |  46.28/ 2.45/ -7.50 ex  2.33 |  41.83/ 2.11/ -9.26 ex  1.86
     stack+0.4x         43.73/ 2.22/-11.11 ex  2.05 |  45.78/ 2.36/ -7.74 ex  2.25 |  41.12/ 2.05/ -9.40 ex  1.80
```

179 events only (the phrase misses most merger 8-Ks); entry after the jump leaves too little spread, and deal breaks drive -9 to -18% drawdowns. Standalone excess Sharpe <= 0.32 OOS; every stack blend lowers Sharpe. 'per share in cash' phrase not run (EDGAR HTTP 500).
