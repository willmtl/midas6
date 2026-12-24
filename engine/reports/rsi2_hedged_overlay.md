# RSI(2) dip-buy hedged with short SPY, as a levered overlay on the live stack (2026-12-23): REFUTED

Script: `engine/experiments/swing_wheel/rsi2_hedged_overlay.py`. Each held ETF (1/15 slot) paired with a short SPY (b=1 or rolling 252-day beta); 5 bp a side, 0.5%/yr borrow on gross. Overlay added k times on top of the stack. CAGR/Sharpe/MaxDD, ex = excess-of-bills Sharpe.

```
stack                      44.90 /  2.36 / -10.98 |  46.77 /  2.53 /  -7.27 |  42.52 /  2.17 /  -9.19
                      all                              | IS 2020-23                     | OOS 2024+
stack                 44.90/ 2.36/-10.98 ex  2.18 |  46.77/ 2.53/ -7.27 ex  2.41 |  42.52/ 2.17/ -9.19 ex  1.91
avg invested 0.118
slot 1/15 b=1        overlay alone ann -1.46% Sharpe -0.89 corr stack -0.02 | IS -1.55 OOS -0.32
  stack + 1x          42.79/ 2.26/-11.20 ex  2.09 |  43.69/ 2.39/ -6.71 ex  2.27 |  41.63/ 2.12/ -9.73 ex  1.87
  stack + 2x          40.67/ 2.15/-12.11 ex  1.97 |  40.66/ 2.23/ -6.72 ex  2.11 |  40.68/ 2.05/-12.11 ex  1.80
  stack + 3x          38.54/ 2.01/-14.49 ex  1.84 |  37.66/ 2.07/ -8.38 ex  1.95 |  39.69/ 1.96/-14.49 ex  1.72
slot 1/15 b=roll252  overlay alone ann -1.32% Sharpe -0.96 corr stack  0.02 | IS -1.38 OOS -0.49
  stack + 1x          42.99/ 2.27/-11.15 ex  2.09 |  44.17/ 2.40/ -7.29 ex  2.28 |  41.47/ 2.11/-10.10 ex  1.86
  stack + 2x          41.07/ 2.16/-12.95 ex  1.98 |  41.59/ 2.27/ -7.53 ex  2.15 |  40.40/ 2.04/-12.95 ex  1.79
  stack + 3x          39.16/ 2.04/-15.72 ex  1.87 |  39.04/ 2.12/ -8.38 ex  2.00 |  39.31/ 1.95/-15.72 ex  1.71
```

Hedged overlay loses about 1.4%/yr (Sharpe -0.9, negative IS and OOS, corr to stack ~0). The dip-buy's long-only profit was market drift, not reversion alpha; the short SPY leg takes it away. Adding it to the stack only lowers Sharpe.
