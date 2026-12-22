# ttt_17_former_leader

Item 17, former leader resurrection. Month-end sampling. Prolonged underperformance: the live top-500 name's 252-session
return trails the EW universe by >= 20 points. Rebound: 21-session return >= +10% and close above its 50-session SMA.
A = rebounding former leaders: top-quintile 12-1 momentum among live names 252 sessions earlier. B = other rebounds with
the same underperformance. Decision at month-end close, entry next close; 21/63-session excess vs EW, A minus B.

Events: A 243, B 1157.

## Tests

```
   item                           test   d_is   t_is  d_oos  t_oos  d_all  t_all    nA      nB      p      q   pass
0    17  A former leader - B other x21 -0.928 -0.676 -3.814 -1.612 -2.114 -1.670   243  1157.0  0.095  0.142  False
1    17  A former leader - B other x63 -0.466 -0.256 -7.946 -2.351 -3.538 -1.960   243  1157.0  0.050  0.142  False
2    17                    A level x21 -1.016 -0.836 -2.852 -1.503 -1.776 -1.680   243     NaN  0.093  0.142  False
3    17                    A level x63 -1.298 -0.646 -5.204 -2.220 -2.915 -1.900   243     NaN  0.057  0.142  False
4    17                    B level x21 -0.138 -0.102  1.248  1.356  0.439  0.500  1157     NaN  0.617  0.737  False
5    17                    B level x63 -1.213 -0.574  2.963  1.291  0.527  0.336  1157     NaN  0.737  0.737  False
```

## Tails of 63-session excess

```
         n  mean   med     p5    p25    p75    p95    win  top5_share  mean_ex_top1
group                                                                              
A IS   164 -1.12 -1.56 -31.39 -12.11   8.35  28.27  45.12     -162.23         -1.43
A OOS   79 -1.40 -4.10 -25.13 -15.55   9.09  32.18  40.51     -151.11         -2.41
B IS   822  1.51  0.23 -34.12 -10.62  11.18  39.40  50.49      226.61          0.34
B OOS  335 -0.36 -2.63 -28.14 -12.23   9.32  38.96  42.09     -758.58         -1.15
```

## Event books (63-session hold)

| book | CAGR % | vol % | Sharpe | Sortino | Omega | MaxDD % | Calmar | worst day % | worst month % | CVaR5 day % |
|---|---|---|---|---|---|---|---|---|---|---|
| A former leader raw IS | 14.7 | 30.7 | 0.60 | 0.90 | 1.12 | -44.9 | 0.33 | -7.4 | -19.4 | -4.31 |
| A former leader excess IS | -4.6 | 19.6 | -0.14 | -0.21 | 0.97 | -37.1 | -0.12 | -5.8 | -13.8 | -2.81 |
| A former leader raw OOS | 7.4 | 27.3 | 0.40 | 0.58 | 1.07 | -24.8 | 0.30 | -6.6 | -13.2 | -3.84 |
| A former leader excess OOS | -8.3 | 21.5 | -0.30 | -0.43 | 0.95 | -34.2 | -0.24 | -6.3 | -12.1 | -3.10 |
| A former leader raw all | 11.5 | 29.3 | 0.52 | 0.77 | 1.10 | -44.9 | 0.26 | -7.4 | -19.4 | -4.12 |
| A former leader excess all | -6.2 | 20.4 | -0.21 | -0.31 | 0.96 | -52.5 | -0.12 | -6.3 | -13.8 | -2.94 |
| A former leader: invested days 95%, mean positions 9.3 |
| B other raw IS | 6.4 | 39.0 | 0.35 | 0.51 | 1.07 | -55.8 | 0.11 | -16.7 | -43.0 | -5.60 |
| B other excess IS | -5.8 | 23.6 | -0.13 | -0.19 | 0.97 | -47.2 | -0.12 | -11.8 | -28.5 | -3.58 |
| B other raw OOS | 15.6 | 19.4 | 0.85 | 1.26 | 1.15 | -20.3 | 0.77 | -5.5 | -8.9 | -2.61 |
| B other excess OOS | -1.3 | 11.6 | -0.05 | -0.08 | 0.99 | -15.6 | -0.08 | -2.6 | -4.5 | -1.54 |
| B other raw all | 10.2 | 32.2 | 0.46 | 0.67 | 1.09 | -55.8 | 0.18 | -16.7 | -43.0 | -4.58 |
| B other excess all | -3.9 | 19.4 | -0.11 | -0.15 | 0.98 | -47.3 | -0.08 | -11.8 | -28.5 | -2.85 |
| B other: invested days 98%, mean positions 42.5 |
| EW universe IS | 14.2 | 26.1 | 0.64 | 0.90 | 1.13 | -42.0 | 0.34 | -13.0 | -20.7 | -3.80 |
| EW universe OOS | 15.9 | 15.0 | 1.06 | 1.56 | 1.21 | -17.4 | 0.91 | -5.7 | -5.8 | -2.09 |
| EW universe all | 14.9 | 22.0 | 0.74 | 1.05 | 1.15 | -42.0 | 0.36 | -13.0 | -20.7 | -3.20 |

