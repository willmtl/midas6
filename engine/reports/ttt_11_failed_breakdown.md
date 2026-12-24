# ttt_11_failed_breakdown

Item 11, failed breakdown recovery. Breakdown day b: a live top-500 name closes below its prior 252-session low (min of
lows over b-252..b-1; first breakdown per name per 21 sessions). Decision at the close of b+3 for BOTH groups: A = close at
b+3 back at or above the broken level (reclaimed within three sessions), B = still below. Entry at the close of b+4.
Primary: 21-session excess vs the equal-weight live universe, A minus B (monthly paired). Also 5 and 63 sessions.

Events: 2618 breakdowns, A reclaimed 913 (35%), B stayed below 1705.

## Tests (excess %, monthly-clustered t; d = mean difference or level)

```
   item                     test   d_is   t_is  d_oos  t_oos  d_all  t_all    nA      nB      p      q   pass
0    11   A reclaim - B below x5 -1.734 -1.073  0.332  0.851 -0.800 -0.883   913  1705.0  0.377  0.822  False
1    11  A reclaim - B below x21 -1.277 -0.425 -0.121 -0.117 -0.755 -0.443   913  1705.0  0.658  0.822  False
2    11  A reclaim - B below x63  4.783  1.074  1.551  0.943  3.322  1.306   913  1705.0  0.192  0.822  False
3    11      A reclaim level x21 -0.051 -0.031 -0.353 -0.509 -0.185 -0.195   913     NaN  0.846  0.846  False
4    11        B below level x21  1.682  0.641 -0.231 -0.251  0.851  0.555  1705     NaN  0.579  0.822  False
```

## Tails of 21-session excess per event

```
          n  mean   med     p5   p25   p75    p95    win  top5_share  mean_ex_top1
group                                                                             
A IS    586 -0.34 -0.41 -19.07 -5.98  4.95  19.24  47.61     -432.62         -0.75
A OOS   327 -0.06 -1.14 -14.32 -5.89  5.59  14.92  45.26    -1880.01         -0.41
B IS   1151 -0.58 -0.39 -24.58 -7.06  5.39  18.84  48.05     -329.20         -1.42
B OOS   554  0.01 -0.53 -17.09 -5.73  5.79  18.80  47.83     9971.38         -0.38
```

## Event books (equal weight, 21-session hold)

| book | CAGR % | vol % | Sharpe | Sortino | Omega | MaxDD % | Calmar | worst day % | worst month % | CVaR5 day % |
|---|---|---|---|---|---|---|---|---|---|---|
| A reclaim raw IS | 15.5 | 57.0 | 0.51 | 0.96 | 1.14 | -56.3 | 0.28 | -19.2 | -26.5 | -6.38 |
| A reclaim excess IS | 7.8 | 47.5 | 0.37 | 0.74 | 1.12 | -58.8 | 0.13 | -16.6 | -26.1 | -5.07 |
| A reclaim raw OOS | 11.4 | 23.9 | 0.57 | 0.87 | 1.11 | -23.0 | 0.50 | -8.2 | -12.6 | -3.10 |
| A reclaim excess OOS | -4.1 | 17.6 | -0.15 | -0.22 | 0.97 | -23.8 | -0.17 | -5.1 | -8.4 | -2.35 |
| A reclaim raw all | 13.7 | 46.0 | 0.49 | 0.89 | 1.13 | -56.3 | 0.24 | -19.2 | -26.5 | -5.25 |
| A reclaim excess all | 2.6 | 37.8 | 0.24 | 0.46 | 1.07 | -58.8 | 0.04 | -16.6 | -26.1 | -4.02 |
| A reclaim: invested days 87%, mean positions 12.6 |
| B below raw IS | 3.8 | 59.3 | 0.36 | 0.56 | 1.10 | -72.8 | 0.05 | -46.0 | -38.2 | -7.07 |
| B below excess IS | -6.2 | 50.8 | 0.12 | 0.20 | 1.04 | -64.4 | -0.10 | -43.2 | -45.9 | -5.18 |
| B below raw OOS | 12.8 | 24.7 | 0.61 | 0.88 | 1.12 | -29.5 | 0.43 | -9.1 | -14.2 | -3.49 |
| B below excess OOS | -2.9 | 18.5 | -0.07 | -0.09 | 0.99 | -41.5 | -0.07 | -8.2 | -15.5 | -2.79 |
| B below raw all | 7.5 | 47.8 | 0.39 | 0.61 | 1.10 | -72.8 | 0.10 | -46.0 | -38.2 | -5.71 |
| B below excess all | -4.8 | 40.4 | 0.07 | 0.12 | 1.02 | -64.4 | -0.08 | -43.2 | -45.9 | -4.24 |
| B below: invested days 91%, mean positions 22.6 |
| EW universe IS | 14.2 | 26.1 | 0.64 | 0.90 | 1.13 | -42.0 | 0.34 | -13.0 | -20.7 | -3.80 |
| EW universe OOS | 15.9 | 15.0 | 1.06 | 1.56 | 1.21 | -17.4 | 0.91 | -5.7 | -5.8 | -2.09 |
| EW universe all | 14.9 | 22.0 | 0.74 | 1.05 | 1.15 | -42.0 | 0.36 | -13.0 | -20.7 | -3.20 |

