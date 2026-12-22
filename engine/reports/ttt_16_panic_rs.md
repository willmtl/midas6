# ttt_16_panic_rs

Item 16, relative strength during panic. Selloff episode: SPY 5-session return <= -4% (first such close per 21 sessions).
At the episode close d: A = live top-500 names with a positive 5-session return (held up), B = all other live names.
A2 = names positive through this AND the previous episode (consecutive selloffs, previous within 126 sessions).
Entry next close; 21/63-session excess vs EW. Episodes are few, so the paired t is per month = per episode.

Episodes 2020+: 17: [datetime.date(2020, 2, 24), datetime.date(2020, 6, 12), datetime.date(2020, 9, 8), datetime.date(2020, 10, 28), datetime.date(2022, 1, 20), datetime.date(2022, 2, 23), datetime.date(2022, 4, 26), datetime.date(2022, 6, 10), datetime.date(2022, 8, 23), datetime.date(2022, 9, 23), datetime.date(2022, 12, 19), datetime.date(2023, 3, 10), datetime.date(2024, 8, 5), datetime.date(2025, 2, 27), datetime.date(2025, 4, 3), datetime.date(2026, 11, 5), datetime.date(2026, 12, 10)]

Events: A 965, B 6468, A2 172.

## Tests

```
   item                    test    d_is   t_is   d_oos  t_oos  d_all  t_all   nA    nB      p      q   pass
0    16  A held up - B rest x21   0.348  0.279  -0.598 -0.150  0.159  0.132  965  6468  0.895  0.895  False
1    16  A held up - B rest x63   3.293  1.434  -9.857 -1.266  0.663  0.250  965  6468  0.802  0.895  False
2    16   A2 twice - B rest x21   4.986  1.588  -9.276    NaN  3.690  1.182  172  6468  0.237  0.475  False
3    16   A2 twice - B rest x63  10.029  2.306 -27.871    NaN  6.583  1.259  172  6468  0.208  0.475  False
```

## Per episode mean 21-session excess

```
               A     B   nA     A2
d                                 
2020-02-24  1.92 -1.07   53    NaN
2020-06-12  8.25 -0.72   33  25.72
2020-09-08  0.75 -0.43  135  15.98
2020-10-28 -7.49  0.22   30   0.17
2022-01-20  2.37 -0.61   76    NaN
2022-02-23  2.66 -1.08   67   2.97
2022-04-26 -0.79 -0.20   36  -1.47
2022-06-10 -0.97  0.13   50   9.67
2022-08-23 -0.72  0.04   68   1.80
2022-09-23 -5.09  0.56   20  -5.11
2022-12-19 -0.44 -0.18   38  -4.23
2023-03-10  0.25 -0.13   16   2.57
2024-08-05 -0.24 -0.02   89    NaN
2025-02-27  4.30 -1.82  141    NaN
2025-04-03 -5.97  1.72  113  -7.55
```

## Tails of 21-session excess

```
           n  mean   med     p5    p25   p75    p95    win  top5_share  mean_ex_top1
group                                                                               
A IS     622  0.59  0.46 -17.84  -5.14  6.17  18.17  51.93      265.22          0.02
A OOS    343 -0.26  0.43 -14.09  -4.65  4.88  10.94  53.06     -252.10         -0.41
B IS    5324 -0.28 -0.35 -16.31  -5.79  5.01  15.95  48.08     -457.83         -0.72
B OOS   1144  0.01 -0.34 -13.70  -5.37  4.85  15.22  47.81    22470.70         -0.37
A2 IS     96  3.51  1.11 -10.77  -4.29  6.58  20.14  56.25       79.24          2.56
A2 OOS    76 -7.55 -6.20 -19.10 -10.33 -4.27   1.47  10.53       -2.74         -7.75
```

## Event books (21-session hold)

| book | CAGR % | vol % | Sharpe | Sortino | Omega | MaxDD % | Calmar | worst day % | worst month % | CVaR5 day % |
|---|---|---|---|---|---|---|---|---|---|---|
| A held up raw IS | 1.6 | 17.2 | 0.18 | 0.24 | 1.07 | -32.1 | 0.05 | -11.1 | -18.5 | -2.90 |
| A held up excess IS | 0.3 | 8.7 | 0.08 | 0.11 | 1.03 | -13.8 | 0.02 | -3.8 | -5.2 | -1.48 |
| A held up raw OOS | 3.0 | 4.2 | 0.74 | 1.28 | 1.57 | -2.9 | 1.05 | -1.9 | -0.3 | -0.02 |
| A held up excess OOS | -0.8 | 5.2 | -0.12 | -0.16 | 0.93 | -7.0 | -0.11 | -5.2 | -4.9 | -0.04 |
| A held up raw all | 2.2 | 13.3 | 0.23 | 0.31 | 1.11 | -32.1 | 0.07 | -11.1 | -18.5 | -2.08 |
| A held up excess all | -0.1 | 7.4 | 0.02 | 0.02 | 1.01 | -16.3 | -0.01 | -5.2 | -5.2 | -1.25 |
| A held up: invested days 18%, mean positions 64.3 |
| B rest raw IS | 0.1 | 19.5 | 0.10 | 0.14 | 1.04 | -37.6 | 0.00 | -13.4 | -22.4 | -3.09 |
| B rest excess IS | -0.4 | 1.1 | -0.34 | -0.48 | 0.88 | -2.6 | -0.14 | -0.4 | -0.7 | -0.19 |
| B rest raw OOS | 3.4 | 9.0 | 0.42 | 0.77 | 1.31 | -10.9 | 0.31 | -4.5 | -5.6 | -0.05 |
| B rest excess OOS | 0.0 | 1.6 | 0.02 | 0.03 | 1.01 | -2.3 | 0.01 | -1.0 | -1.7 | -0.01 |
| B rest raw all | 1.5 | 15.9 | 0.17 | 0.24 | 1.08 | -37.6 | 0.04 | -13.4 | -22.4 | -2.38 |
| B rest excess all | -0.2 | 1.3 | -0.15 | -0.22 | 0.93 | -3.2 | -0.06 | -1.0 | -1.7 | -0.20 |
| B rest: invested days 18%, mean positions 431.2 |
| EW universe IS | 14.2 | 26.1 | 0.64 | 0.90 | 1.13 | -42.0 | 0.34 | -13.0 | -20.7 | -3.80 |
| EW universe OOS | 15.9 | 15.0 | 1.06 | 1.56 | 1.21 | -17.4 | 0.91 | -5.7 | -5.8 | -2.09 |
| EW universe all | 14.9 | 22.0 | 0.74 | 1.05 | 1.15 | -42.0 | 0.36 | -13.0 | -20.7 | -3.20 |

