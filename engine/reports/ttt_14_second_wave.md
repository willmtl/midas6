# ttt_14_second_wave

Item 14, second-wave momentum. Breakout day: a live top-500 name closes above its prior 252-session high (max of highs
over d-252..d-1). A = first breakout: no breakout in the prior 252 sessions. B = second breakout: an earlier breakout 21-126
sessions ago, none in the last 20 sessions (consolidation), and a pullback of at least 8% (min close of the last 20 sessions
<= 0.92 x max close of the last 126). Both judged at the breakout close, entry next close. Primary 21-session excess vs EW,
B minus A. Also each group's level vs EW and 5/63 sessions.

Events: first breakouts 1060, second breakouts 1783.

## Tests (excess %, monthly-clustered t)

```
   item                    test   d_is   t_is  d_oos  t_oos  d_all  t_all    nA      nB      p      q   pass
0    14   B second - A first x5  1.093  1.446 -0.238 -0.556  0.554  1.141  1783  1060.0  0.254  0.674  False
1    14  B second - A first x21 -2.107 -1.215  0.872  1.205 -0.900 -0.833  1783  1060.0  0.405  0.674  False
2    14  B second - A first x63 -1.431 -0.531  1.465  0.591 -0.258 -0.137  1783  1060.0  0.891  0.891  False
3    14       A first level x21  1.850  1.088 -0.168 -0.265  1.032  0.988  1060     NaN  0.323  0.674  False
4    14      B second level x21 -0.217 -0.332  0.737  1.301  0.172  0.380  1783     NaN  0.704  0.880  False
```

## Tails of 21-session excess

```
                n  mean   med     p5   p25   p75    p95    win  top5_share  mean_ex_top1
group                                                                                   
A first IS    617  0.40 -0.10 -14.04 -4.57  4.08  17.10  49.76      375.53         -0.20
A first OOS   443 -0.07 -0.93 -15.38 -5.39  4.26  15.66  46.50    -1981.89         -0.52
B second IS   997 -0.36 -0.49 -15.23 -5.79  4.63  13.73  47.94     -304.43         -0.72
B second OOS  786  0.70 -0.00 -14.31 -5.31  5.56  17.97  50.00      226.70          0.13
```

## Event books (21-session hold)

| book | CAGR % | vol % | Sharpe | Sortino | Omega | MaxDD % | Calmar | worst day % | worst month % | CVaR5 day % |
|---|---|---|---|---|---|---|---|---|---|---|
| A first raw IS | 24.5 | 27.7 | 0.93 | 1.44 | 1.20 | -34.3 | 0.71 | -10.6 | -11.9 | -3.85 |
| A first excess IS | 7.5 | 24.7 | 0.42 | 0.60 | 1.09 | -31.5 | 0.24 | -8.5 | -18.2 | -3.90 |
| A first raw OOS | 8.9 | 21.6 | 0.50 | 0.66 | 1.10 | -24.9 | 0.36 | -14.8 | -8.0 | -3.27 |
| A first excess OOS | -6.8 | 18.5 | -0.28 | -0.36 | 0.94 | -24.5 | -0.28 | -14.5 | -6.9 | -2.88 |
| A first raw all | 17.6 | 25.3 | 0.77 | 1.13 | 1.16 | -34.3 | 0.51 | -14.8 | -11.9 | -3.64 |
| A first excess all | 1.2 | 22.3 | 0.17 | 0.23 | 1.04 | -41.8 | 0.03 | -14.5 | -18.2 | -3.54 |
| A first: invested days 95%, mean positions 13.4 |
| B second raw IS | 8.0 | 24.1 | 0.44 | 0.61 | 1.08 | -35.8 | 0.22 | -9.1 | -18.5 | -3.66 |
| B second excess IS | -6.3 | 19.6 | -0.23 | -0.31 | 0.96 | -40.3 | -0.16 | -9.6 | -12.8 | -3.18 |
| B second raw OOS | 19.8 | 18.0 | 1.09 | 1.61 | 1.22 | -20.5 | 0.97 | -6.3 | -13.7 | -2.49 |
| B second excess OOS | 3.2 | 13.2 | 0.30 | 0.42 | 1.06 | -17.3 | 0.18 | -5.3 | -8.8 | -1.94 |
| B second raw all | 12.9 | 21.7 | 0.67 | 0.94 | 1.13 | -35.8 | 0.36 | -9.1 | -18.5 | -3.25 |
| B second excess all | -2.4 | 17.1 | -0.05 | -0.07 | 0.99 | -40.3 | -0.06 | -9.6 | -12.8 | -2.71 |
| B second: invested days 97%, mean positions 22.2 |
| EW universe IS | 14.2 | 26.1 | 0.64 | 0.90 | 1.13 | -42.0 | 0.34 | -13.0 | -20.7 | -3.80 |
| EW universe OOS | 15.9 | 15.0 | 1.06 | 1.56 | 1.21 | -17.4 | 0.91 | -5.7 | -5.8 | -2.09 |
| EW universe all | 14.9 | 22.0 | 0.74 | 1.05 | 1.15 | -42.0 | 0.36 | -13.0 | -20.7 | -3.20 |

