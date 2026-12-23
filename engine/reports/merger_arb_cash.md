# Merger arb, 8-K phrase 'per share in cash' (long target) vs live stack (2026-12-23): REFUTED

Script: `engine/experiments/swing_wheel/merger_arb_cash.py` (runs merger_arb.py on this phrase; EDGAR HTTP 500s retried 10x with 10-60 s backoff, all 122 months fetched). CAGR/Sharpe/MaxDD | IS 2020-23 | OOS 2024+, ex = excess-of-bills Sharpe.

```
stack                      44.90 /  2.36 / -10.98 |  46.77 /  2.53 /  -7.27 |  42.52 /  2.17 /  -9.19
"per share in cash" side 1 events 955
  ('all', 5)     alone  -3.92/-0.55/-30.09 ex -0.98 |  -0.18/-0.00/-10.40 ex -0.33 |  -8.56/-1.07/-24.65 ex -1.60 corr  0.09
     stack+0.2x         42.94/ 2.25/-10.97 ex  2.08 |  46.18/ 2.48/ -7.20 ex  2.36 |  38.85/ 1.99/ -8.99 ex  1.74
     stack+0.4x         40.98/ 2.13/-10.97 ex  1.96 |  45.57/ 2.42/ -7.13 ex  2.30 |  35.24/ 1.80/ -9.19 ex  1.56
  ('all', 21)    alone  -4.49/-0.26/-32.85 ex -0.47 |  -5.84/-0.33/-32.85 ex -0.45 |  -2.72/-0.16/-20.64 ex -0.50 corr  0.21
     stack+0.2x         42.83/ 2.17/-11.07 ex  2.00 |  44.61/ 2.32/ -7.11 ex  2.20 |  40.57/ 2.00/ -9.28 ex  1.76
     stack+0.4x         40.69/ 1.96/-11.16 ex  1.80 |  42.36/ 2.07/ -9.12 ex  1.97 |  38.56/ 1.82/-10.10 ex  1.60
  ('all', 63)    alone   2.15/ 0.21/-37.85 ex  0.06 |  -0.83/ 0.09/-37.85 ex  0.02 |   6.14/ 0.54/-10.27 ex  0.20 corr  0.25
     stack+0.2x         44.92/ 2.18/-11.26 ex  2.01 |  46.37/ 2.23/ -7.97 ex  2.12 |  43.06/ 2.11/ -8.95 ex  1.87
     stack+0.4x         44.70/ 1.95/-13.57 ex  1.81 |  45.62/ 1.90/-13.57 ex  1.81 |  43.51/ 2.03/-10.23 ex  1.80
  ('small', 5)   alone  -2.03/-0.59/-13.14 ex -1.46 |  -0.98/-0.30/ -6.14 ex -0.91 |  -3.37/-0.92/ -9.63 ex -2.09 corr  0.10
     stack+0.2x         43.47/ 2.29/-11.00 ex  2.11 |  45.92/ 2.48/ -7.81 ex  2.36 |  40.35/ 2.07/ -9.13 ex  1.82
     stack+0.4x         42.04/ 2.21/-11.03 ex  2.04 |  45.07/ 2.42/ -8.35 ex  2.30 |  38.20/ 1.97/ -9.06 ex  1.72
  ('small', 21)  alone  -2.10/-0.29/-18.88 ex -0.73 |  -3.83/-0.64/-18.88 ex -0.96 |   0.18/ 0.06/ -9.88 ex -0.52 corr  0.12
     stack+0.2x         43.46/ 2.27/-10.92 ex  2.09 |  45.09/ 2.43/ -8.63 ex  2.31 |  41.37/ 2.09/ -9.26 ex  1.84
     stack+0.4x         42.01/ 2.17/-10.85 ex  2.00 |  43.42/ 2.32/ -9.98 ex  2.20 |  40.20/ 2.00/ -9.75 ex  1.76
  ('small', 63)  alone  -1.19/-0.03/-33.25 ex -0.26 |  -5.00/-0.33/-33.25 ex -0.47 |   3.97/ 0.38/-14.13 ex  0.03 corr  0.22
     stack+0.2x         43.77/ 2.22/-11.22 ex  2.05 |  44.79/ 2.33/-10.18 ex  2.21 |  42.46/ 2.09/ -8.95 ex  1.85
     stack+0.4x         42.56/ 2.05/-13.03 ex  1.89 |  42.74/ 2.11/-13.03 ex  2.00 |  42.32/ 1.99/-10.94 ex  1.76
```

955 events. Alone Sharpe -0.59 to 0.21, drawdowns -13% to -38%, corr to stack 0.09-0.25. Best blend 2.29 vs stack 2.36. Entry the open after the 8-K leaves no spread worth the deal-break tail. Merger arb is closed.
