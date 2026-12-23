# Live stack hedged with short QQQ futures, then levered (2026-12-23): REFUTED

Script: `engine/experiments/swing_wheel/stack_beta_hedge.py`. Hedge return r - b*(QQQ - bills); leverage back to stack vol paying bills + 0.5%. CAGR/Sharpe/MaxDD, ex = excess-of-bills Sharpe.

```
full-sample beta 0.28, corr 0.43
                      all                             | IS 2020-23                     | OOS 2024+
stack               44.90/ 2.36/-10.98 ex  2.18 |  46.77/ 2.53/ -7.27 ex  2.41 |  42.52/ 2.17/ -9.19 ex  1.91
QQQ                 19.03/ 0.82/-35.12 ex  0.70 |  18.93/ 0.77/-35.12 ex  0.70 |  19.16/ 0.90/-22.77 ex  0.71
hedge b=0.25        38.97/ 2.31/-10.16 ex  2.11 |  40.13/ 2.39/ -7.91 ex  2.26 |  37.49/ 2.21/ -9.46 ex  1.92
  lev x1.11         43.18/ 2.29/-11.20 ex  2.11 |  44.66/ 2.38/ -8.78 ex  2.26 |  41.29/ 2.17/-10.65 ex  1.92
hedge b=0.5         32.76/ 1.88/-13.74 ex  1.69 |  33.17/ 1.82/-13.74 ex  1.71 |  32.23/ 1.96/-13.37 ex  1.67
  lev x1.03         33.81/ 1.87/-14.20 ex  1.69 |  34.28/ 1.82/-14.20 ex  1.71 |  33.20/ 1.95/-13.85 ex  1.67
hedge b=0.28        38.33/ 2.28/-10.07 ex  2.08 |  39.40/ 2.35/ -8.49 ex  2.22 |  36.94/ 2.19/ -9.57 ex  1.91
  lev x1.11         42.49/ 2.26/-11.12 ex  2.08 |  43.88/ 2.33/ -9.43 ex  2.21 |  40.71/ 2.16/-10.79 ex  1.90
hedge roll63        33.63/ 2.16/-11.43 ex  1.94 |  38.67/ 2.46/ -8.23 ex  2.32 |  27.37/ 1.78/ -8.12 ex  1.48
  lev x1.17         39.32/ 2.12/-13.62 ex  1.94 |  45.76/ 2.43/ -9.61 ex  2.31 |  31.40/ 1.73/ -9.74 ex  1.47
stack worst-5% days mean -2.23%, hedged(b=0.28) -1.66% | best-5% 2.74% vs 2.18%
```

Stack beta to QQQ is only 0.28 (corr 0.43): its edge is premium, not market drift. Shorting QQQ gives back QQQ's +19%/yr drift and cuts vol less than return, so Sharpe falls at every b (OOS flat at best: 1.92 vs 1.91). Leverage leaves Sharpe unchanged by construction. Shorting the index cannot lift the stack toward 4.
