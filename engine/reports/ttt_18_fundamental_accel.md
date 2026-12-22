# ttt_18_fundamental_accel

Item 18, fundamental acceleration vs growth level. Month-end sampling 2020+, live PIT top 500. For each name the latest
quarterly report with avail_date <= month-end (avail_date = period_end + 45 days, so only published results; reports older
than 200 days dropped). Level = revenue YoY growth of that quarter; acceleration = YoY growth minus the prior quarter's YoY
growth. Monthly quintile sorts; Q5 - Q1 of 21- and 63-session excess vs EW (entry next close). Also acceleration within the
top growth tercile, and acceleration among fresh reports (published within the last month). 63-session months overlap.

Name-months: 40508, months 82.

## Tests

```
   item                                         test   d_is   t_is  d_oos  t_oos  d_all  t_all  nA  nB      p      q   pass
0    18                            rev_yoy Q5-Q1 x21 -0.678 -0.866  0.651  0.957 -0.127 -0.235  82 NaN  0.814  0.852  False
1    18                            rev_yoy Q5-Q1 x63 -2.051 -1.341  2.084  1.824 -0.397 -0.380  80 NaN  0.704  0.852  False
2    18                            rev_acc Q5-Q1 x21  0.595  1.273 -0.112 -0.285  0.302  0.948  82 NaN  0.343  0.699  False
3    18                            rev_acc Q5-Q1 x63  0.864  1.192 -0.557 -1.127  0.295  0.613  80 NaN  0.540  0.852  False
4    18  rev_acc Q5-Q1 within top growth tercile x21  0.409  0.822 -0.420 -0.889  0.065  0.186  82 NaN  0.852  0.852  False
5    18  rev_acc Q5-Q1 within top growth tercile x63  0.513  0.561 -2.711 -3.764 -0.777 -1.210  80 NaN  0.226  0.699  False
6    18              rev_acc Q5-Q1 fresh reports x21  0.340  0.558  0.630  1.460  0.460  1.158  82 NaN  0.247  0.699  False
7    18              rev_acc Q5-Q1 fresh reports x63  1.682  1.335 -0.595 -0.758  0.771  0.935  80 NaN  0.350  0.699  False
```

## Quintile means

```
rev_yoy: mean monthly x21 by quintile (IS | OOS)
q       1     2     3     4     5
IS   0.54  0.18 -0.42 -0.52 -0.14
OOS  0.00 -0.07 -0.38 -0.37  0.65

rev_yoy: mean monthly x63 by quintile (IS | OOS)
q       1     2     3     4     5
IS   1.90  0.27 -1.29 -1.85 -0.15
OOS -0.09 -0.78 -1.03 -0.74  2.00

rev_acc: mean monthly x21 by quintile (IS | OOS)
q       1     2     3     4     5
IS  -0.19 -0.27 -0.25 -0.05  0.40
OOS  0.22 -0.10 -0.19 -0.21  0.11

rev_acc: mean monthly x63 by quintile (IS | OOS)
q       1     2     3     4     5
IS  -0.23 -0.53 -0.65 -0.34  0.64
OOS  0.57 -0.33 -0.22 -0.67  0.01
```

## Tails of 21-session excess, top quintile

```
                   n  mean   med     p5   p25   p75    p95    win  top5_share  mean_ex_top1
group                                                                                      
top accel IS    4742  0.40 -0.22 -15.11 -5.22  5.09  17.38  48.92      386.64         -0.20
top accel OOS   3345  0.11 -0.52 -15.31 -5.88  5.01  16.83  47.06     1289.96         -0.43
top growth IS   4744 -0.14 -0.58 -16.53 -6.00  5.24  18.03  46.90    -1008.08         -0.58
top growth OOS  3347  0.69 -0.15 -16.29 -5.73  5.70  20.44  49.33      246.44          0.08
```

## Books (top quintile, monthly, 21-session hold)

| book | CAGR % | vol % | Sharpe | Sortino | Omega | MaxDD % | Calmar | worst day % | worst month % | CVaR5 day % |
|---|---|---|---|---|---|---|---|---|---|---|
| top accel raw IS | 20.1 | 27.8 | 0.80 | 1.12 | 1.17 | -45.2 | 0.44 | -14.2 | -24.6 | -3.95 |
| top accel excess IS | 4.7 | 6.4 | 0.76 | 1.12 | 1.15 | -8.6 | 0.55 | -2.8 | -4.1 | -0.89 |
| top accel raw OOS | 18.0 | 16.8 | 1.07 | 1.55 | 1.22 | -20.2 | 0.89 | -6.3 | -6.2 | -2.44 |
| top accel excess OOS | -0.3 | 6.7 | -0.01 | -0.02 | 1.00 | -8.2 | -0.04 | -3.5 | -3.3 | -1.08 |
| top accel raw all | 19.2 | 23.8 | 0.86 | 1.22 | 1.18 | -45.2 | 0.43 | -14.2 | -24.6 | -3.41 |
| top accel excess all | 2.6 | 6.5 | 0.42 | 0.59 | 1.08 | -8.6 | 0.30 | -3.5 | -4.1 | -0.97 |
| top accel: invested days 96%, mean positions 100.8 |
| top growth raw IS | 15.9 | 26.8 | 0.68 | 0.96 | 1.13 | -38.6 | 0.41 | -12.4 | -16.4 | -3.92 |
| top growth excess IS | 0.5 | 9.3 | 0.10 | 0.13 | 1.02 | -20.3 | 0.03 | -6.5 | -5.6 | -1.42 |
| top growth raw OOS | 26.5 | 19.4 | 1.31 | 1.90 | 1.28 | -20.8 | 1.27 | -6.7 | -5.4 | -2.87 |
| top growth excess OOS | 7.0 | 10.0 | 0.73 | 0.98 | 1.14 | -13.9 | 0.51 | -3.7 | -6.7 | -1.63 |
| top growth raw all | 20.3 | 23.9 | 0.89 | 1.26 | 1.18 | -38.6 | 0.52 | -12.4 | -16.4 | -3.51 |
| top growth excess all | 3.2 | 9.6 | 0.38 | 0.50 | 1.07 | -20.3 | 0.16 | -6.5 | -6.7 | -1.52 |
| top growth: invested days 96%, mean positions 100.9 |
| EW universe IS | 14.2 | 26.1 | 0.64 | 0.90 | 1.13 | -42.0 | 0.34 | -13.0 | -20.7 | -3.80 |
| EW universe OOS | 15.9 | 15.0 | 1.06 | 1.56 | 1.21 | -17.4 | 0.91 | -5.7 | -5.8 | -2.09 |
| EW universe all | 14.9 | 22.0 | 0.74 | 1.05 | 1.15 | -42.0 | 0.36 | -13.0 | -20.7 | -3.20 |

