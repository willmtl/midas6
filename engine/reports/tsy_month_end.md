# Treasury month-end extension (`swing_wheel/tsy_month_end.py`)
Long TLT / IEF over the month's last k trading days, cash otherwise; 2 bp a side; excess over bills. Stack alone 2.19 / IS 2.42 / OOS 1.91.

| leg | ex 2008+ | pre-2020 | IS 20-23 | OOS 24+ | %/yr | corr stack | neg yrs | stack + 1x all / IS / OOS |
|---|---|---|---|---|---|---|---|---|
| TLT last 1 | 0.43 | 0.76 | 0.19 | -0.69 | 1.34 | -0.01 | 7/20 | 2.10 / 2.37 / 1.79 |
| TLT last 3 | 0.73 | 1.01 | 0.37 | 0.03 | 3.84 | -0.04 | 1/20 | 2.15 / 2.40 / 1.86 |
| TLT last 5 | 0.70 | 0.93 | 0.15 | 0.67 | 4.76 | -0.02 | 4/20 | 2.10 / 2.18 / 2.01 |
| IEF last 1 | 0.48 | 0.62 | 0.41 | -0.02 | 0.66 | -0.01 | 6/20 | 2.19 / 2.44 / 1.90 |
| IEF last 3 | 0.87 | 1.01 | 0.68 | 0.57 | 2.13 | -0.01 | 3/20 | 2.25 / 2.49 / 1.96 |
| IEF last 5 | 0.84 | 0.98 | 0.37 | 1.07 | 2.66 | 0.01 | 5/20 | 2.23 / 2.40 / 2.04 |

REFUTED for the Sharpe-4 goal: real but weak (about 0.85 at best, fading since 2020); adds at most +0.06 to the stack.
