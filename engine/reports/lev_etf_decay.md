# Short TQQQ + SQQQ decay pair as overlay on the live stack (2026-12-23): REFUTED

Script: `engine/experiments/swing_wheel/lev_etf_decay.py`. Equal short notional, reset every N sessions; borrow TQQQ 1%/yr, SQQQ 4%/yr, 5 bp a side; proceeds earn bills. CAGR/Sharpe/MaxDD, ex = excess-of-bills Sharpe.

```
stack                      44.90 /  2.36 / -10.98 |  46.77 /  2.53 /  -7.27 |  42.52 /  2.17 /  -9.19
                      all                              | IS 2020-23                     | OOS 2024+
stack                 44.93/ 2.36/-10.98 ex  2.18 |  46.77/ 2.53/ -7.27 ex  2.41 |  42.58/ 2.17/ -9.19 ex  1.92
pair N=5   alone ann   3.53% Sharpe  0.44 (IS  1.01 OOS -0.97) worst day -3.60% corr stack  0.18, on stack worst-5% days 0.02%
  stack + 0.5x        47.23/ 2.30/-11.07 ex  2.14 |  53.70/ 2.56/ -7.91 ex  2.45 |  39.24/ 1.98/-11.00 ex  1.73
  stack + 1.0x        49.35/ 2.17/-13.31 ex  2.01 |  60.63/ 2.45/ -8.57 ex  2.35 |  35.90/ 1.77/-13.31 ex  1.54
  stack + 2.0x        53.06/ 1.84/-19.69 ex  1.72 |  74.38/ 2.15/-11.91 ex  2.08 |  29.25/ 1.35/-19.69 ex  1.14
pair N=21  alone ann   1.01% Sharpe  0.08 (IS  0.32 OOS -0.47) worst day -5.18% corr stack  0.11, on stack worst-5% days 0.09%
  stack + 0.5x        45.19/ 2.13/-11.54 ex  1.97 |  49.75/ 2.23/-11.54 ex  2.13 |  39.47/ 2.00/-11.22 ex  1.75
  stack + 1.0x        44.83/ 1.78/-15.66 ex  1.65 |  51.91/ 1.83/-15.66 ex  1.76 |  36.14/ 1.72/-14.81 ex  1.50
  stack + 2.0x        42.38/ 1.24/-23.73 ex  1.15 |  53.72/ 1.31/-23.48 ex  1.26 |  28.91/ 1.17/-23.73 ex  0.99
pair N=63  alone ann   8.88% Sharpe  0.51 (IS  0.63 OOS  0.34) worst day -5.26% corr stack  0.18, on stack worst-5% days 0.20%
  stack + 0.5x        50.62/ 2.17/-10.87 ex  2.02 |  54.27/ 2.24/ -8.79 ex  2.15 |  46.01/ 2.08/-10.87 ex  1.85
  stack + 1.0x        55.47/ 1.84/-14.72 ex  1.72 |  60.91/ 1.88/-11.67 ex  1.81 |  48.68/ 1.78/-14.72 ex  1.60
  stack + 2.0x        62.42/ 1.38/-24.48 ex  1.31 |  71.15/ 1.44/-24.48 ex  1.40 |  51.77/ 1.30/-22.23 ex  1.18
```

Pair Sharpe 0.08-0.51 alone, OOS 2024+ negative at N=5/21 (trending market eats the decay), corr to stack 0.11-0.18. Every blend lowers Sharpe.
