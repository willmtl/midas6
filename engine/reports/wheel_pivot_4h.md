```
QQQ wheel, put strike / timing from the fill day's 09:30-13:30 4h floor pivots; control = live wheel
  control                        all                  cagr 25.90 dd -11.12 sharpe 1.49 omega 1.44 sortino 1.53 cvar5m -4.57 martin 8.90 worst_d -6.02 worst_m -5.41
  control                        IS 2020-23           cagr 30.81 dd -10.48 sharpe 1.68 omega 1.51 sortino 1.70 cvar5m -4.76 martin 10.16 worst_d -5.62 worst_m -5.41
  control                        OOS 2024+            cagr 19.83 dd -11.12 sharpe 1.23 omega 1.36 sortino 1.30 cvar5m -4.27 martin 7.24 worst_d -6.02 worst_m -4.31
  control                        slide 21-11..22-12   cagr 13.34 dd -9.45 sharpe 0.78 omega 1.20 sortino 0.90 cvar5m -5.41 martin 4.66 worst_d -4.24 worst_m -5.41
  strike S1                      all                  cagr 26.55 dd -19.90 sharpe 1.18 omega 1.27 sortino 1.42 cvar5m -5.92 martin 4.79 worst_d -11.63 worst_m -8.62
  strike S1                      IS 2020-23           cagr 28.93 dd -19.90 sharpe 1.18 omega 1.26 sortino 1.44 cvar5m -6.49 martin 4.28 worst_d -11.63 worst_m -8.62
  strike S1                      OOS 2024+            cagr 23.55 dd -12.29 sharpe 1.21 omega 1.28 sortino 1.42 cvar5m -4.67 martin 6.95 worst_d -6.01 worst_m -5.11
  strike S1                      slide 21-11..22-12   cagr -7.09 dd -17.92 sharpe -0.19 omega 0.96 sortino -0.27 cvar5m -8.62 martin -0.79 worst_d -4.62 worst_m -8.62
  strike S2                      all                  cagr 25.09 dd -17.73 sharpe 1.19 omega 1.29 sortino 1.31 cvar5m -5.57 martin 5.29 worst_d -11.50 worst_m -8.05
  strike S2                      IS 2020-23           cagr 24.44 dd -17.73 sharpe 1.08 omega 1.26 sortino 1.20 cvar5m -6.08 martin 4.30 worst_d -11.50 worst_m -8.05
  strike S2                      OOS 2024+            cagr 25.93 dd -11.99 sharpe 1.40 omega 1.35 sortino 1.56 cvar5m -4.46 martin 8.27 worst_d -5.93 worst_m -4.81
  strike S2                      slide 21-11..22-12   cagr -3.45 dd -15.63 sharpe -0.03 omega 0.99 sortino -0.05 cvar5m -8.05 martin -0.49 worst_d -4.49 worst_m -8.05
  time <= S1                     all                  cagr 9.50 dd -13.09 sharpe 1.03 omega 1.40 sortino 0.72 cvar5m -4.75 martin 4.18 worst_d -4.48 worst_m -8.22
  time <= S1                     IS 2020-23           cagr 11.40 dd -13.09 sharpe 1.00 omega 1.33 sortino 0.81 cvar5m -5.91 martin 4.13 worst_d -4.48 worst_m -8.22
  time <= S1                     OOS 2024+            cagr 7.10 dd -6.47 sharpe 1.38 omega 1.71 sortino 0.82 cvar5m -1.93 martin 5.05 worst_d -1.88 worst_m -3.98
  time <= S1                     slide 21-11..22-12   cagr -3.06 dd -13.09 sharpe -0.10 omega 0.97 sortino -0.09 cvar5m -8.22 martin -0.71 worst_d -4.48 worst_m -8.22
  time skip < S2                 all                  cagr 24.31 dd -12.11 sharpe 1.40 omega 1.41 sortino 1.43 cvar5m -4.61 martin 7.66 worst_d -6.02 worst_m -5.41
  time skip < S2                 IS 2020-23           cagr 30.77 dd -10.48 sharpe 1.68 omega 1.51 sortino 1.70 cvar5m -4.76 martin 10.14 worst_d -5.62 worst_m -5.41
  time skip < S2                 OOS 2024+            cagr 16.42 dd -12.11 sharpe 1.02 omega 1.28 sortino 1.06 cvar5m -4.37 martin 4.92 worst_d -6.02 worst_m -4.42
  time skip < S2                 slide 21-11..22-12   cagr 13.34 dd -9.45 sharpe 0.78 omega 1.20 sortino 0.90 cvar5m -5.41 martin 4.66 worst_d -4.24 worst_m -5.41
month gap vs control (pp):
  strike S1: months 81 better 38 worse 43 sum gap 19.74pp, without best 3 -12.80pp; best 2026-04 +13.71, 2020-11 +9.47, 2026-05 +9.37; worst 2022-04 -9.50, 2022-09 -6.98, 2026-10 -5.90
  strike S2: months 81 better 45 worse 36 sum gap 9.42pp, without best 3 -22.55pp; best 2026-04 +13.38, 2020-11 +9.41, 2026-05 +9.18; worst 2022-04 -8.93, 2022-09 -5.91, 2026-10 -5.60
  time <= S1: months 81 better 21 worse 60 sum gap -93.56pp, without best 3 -112.16pp; best 2023-03 +6.90, 2023-05 +6.04, 2020-09 +5.66; worst 2020-04 -12.98, 2020-08 -10.52, 2022-04 -9.10
  time skip < S2: months 81 better 31 worse 15 sum gap -8.59pp, without best 3 -8.68pp; best 2024-10 +0.07, 2023-11 +0.01, 2025-05 +0.01; worst 2026-10 -5.22, 2026-11 -3.18, 2023-04 -0.09
timing gate [blocked, sold] put attempts: {'time <= S1': [644, 61], 'time skip < S2': [3, 150]}
put strike picked (OTM % / |delta| quantiles 10/50/90):
  strike S1: n 61 otm [0.21, 0.66, 1.49] delta [0.29, 0.39, 0.46]
  strike S2: n 96 otm [0.51, 1.28, 2.65] delta [0.2, 0.33, 0.4]
```
