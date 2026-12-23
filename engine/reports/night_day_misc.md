# Overnight legs on non-equity ETFs + BTC weekend (`swing_wheel/night_day_misc.py`)
Close->open (night, funded at bills) and open->close (day), 1 bp a side per leg per day; excess Sharpe. Stack OOS 1.91.

| ETF | night 2010+ | pre-2020 | IS 20-23 | OOS 24+ | corr stack | stack + 1x OOS |
|---|---|---|---|---|---|---|
| GLD | 0.16 | -0.18 | 0.21 | 0.86 | 0.08 | 1.93 |
| TLT | -0.69 | -0.43 | -0.86 | -1.26 | -0.03 | 1.04 |
| SLV | 0.30 | 0.11 | 0.34 | 0.68 | 0.09 | 1.43 |
| USO | -0.14 | -0.63 | 0.15 | 0.42 | 0.03 | 1.28 |
| EEM | -0.13 | -0.07 | -0.42 | 0.10 | 0.24 | 1.24 |
| EFA | -0.41 | -0.52 | -0.36 | -0.08 | 0.24 | 1.37 |
| HYG | -0.37 | 0.11 | -0.72 | -1.42 | 0.20 | 1.55 |
| XLU | -0.02 | -0.53 | -0.03 | 1.38 | 0.19 | 2.30 |

Day legs are all between -0.53 and 0.22 over 2010+. BTC-USD (365-day Sharpe): Sat+Sun 0.95 (pre-2020 1.26, OOS 0.84);
Mon-Fri 0.98 (1.21, 0.20).

REFUTED: no leg is stable across periods. XLU night OOS 1.38 is noise (2010+ -0.02, pre-2020 -0.53).
