# ttt_15_quiet_accumulation

Item 15, quiet accumulation. Range compression: 20-session ATR / close in the bottom 20% of the name's own prior 252
sessions (live top-500, first signal per name per 21 sessions). Split by volume: rising = 10-day / 50-day average volume
> 1.2, falling = < 0.8. Questions: (1) does rising volume predict expansion (larger |21-session raw return| and higher
next-21 realized volatility relative to the compressed ATR) than falling volume; (2) is direction predictable (signed
21-session excess vs EW, and for rising volume, the sign split by the prior 20-session trend). Entry next close.

Events: compressed 15317, rising volume 914, falling volume 4383.

## Tests (monthly-clustered t)

```
   item                                   test   d_is   t_is  d_oos  t_oos  d_all  t_all     nA      nB      p      q   pass
0    15               rising - falling vol a21 -2.249 -1.693 -0.145 -0.173 -1.388 -1.613    914  4383.0  0.107  0.373  False
1    15              rising - falling vol volx -0.103 -2.001 -0.060 -1.249 -0.085 -2.369    914  4383.0  0.018  0.125  False
2    15               rising - falling vol x21 -0.057 -0.042 -1.463 -1.712 -0.632 -0.718    914  4383.0  0.473  0.897  False
3    15               rising - falling vol x63  0.062  0.039 -1.451 -0.781 -0.557 -0.466    914  4383.0  0.641  0.897  False
4    15  rising vol: up-trend - down-trend x21  0.103  0.134 -1.331 -0.748 -0.504 -0.580    603   311.0  0.562  0.897  False
5    15                   rising vol level x21  1.359  1.688 -1.873 -2.557  0.037  0.062    914     NaN  0.950  0.950  False
6    15               all compressed level x21  0.841  1.354 -0.891 -2.559  0.117  0.294  15317     NaN  0.769  0.897  False
```

## Tails of 21-session excess

```
                 n  mean   med     p5   p25   p75    p95    win  top5_share  mean_ex_top1
group                                                                                    
rising IS      665  0.52 -0.14 -10.66 -4.33  3.80  13.92  48.42      273.22         -0.01
rising OOS     249 -0.79 -0.61 -12.95 -4.75  3.34  11.32  44.58     -103.43         -1.02
falling IS    2766 -0.03 -0.25 -14.16 -5.09  4.90  15.01  48.52    -4013.31         -0.43
falling OOS   1617 -0.26 -0.59 -14.43 -5.62  4.81  14.86  46.88     -434.81         -0.62
all IS       10286  0.07 -0.26 -12.62 -4.64  4.32  13.47  48.31     1731.43         -0.35
all OOS       5031 -0.38 -0.59 -13.87 -5.54  4.29  14.15  46.31     -286.73         -0.76
```

## Event books (21-session hold)

| book | CAGR % | vol % | Sharpe | Sortino | Omega | MaxDD % | Calmar | worst day % | worst month % | CVaR5 day % |
|---|---|---|---|---|---|---|---|---|---|---|
| rising vol raw IS | 12.3 | 26.8 | 0.57 | 0.76 | 1.14 | -47.4 | 0.26 | -16.9 | -38.9 | -3.87 |
| rising vol excess IS | 6.0 | 19.2 | 0.40 | 0.62 | 1.10 | -32.2 | 0.19 | -9.1 | -18.1 | -2.76 |
| rising vol raw OOS | -10.9 | 21.5 | -0.43 | -0.54 | 0.91 | -38.6 | -0.28 | -10.4 | -15.8 | -3.76 |
| rising vol excess OOS | -18.4 | 17.9 | -1.04 | -1.30 | 0.78 | -45.0 | -0.41 | -10.1 | -14.4 | -3.19 |
| rising vol raw all | 1.8 | 24.7 | 0.20 | 0.26 | 1.05 | -47.4 | 0.04 | -16.9 | -38.9 | -3.82 |
| rising vol excess all | -5.1 | 18.7 | -0.19 | -0.26 | 0.96 | -45.2 | -0.11 | -10.1 | -18.1 | -2.94 |
| rising vol: invested days 81%, mean positions 13.6 |
| falling vol raw IS | 2.4 | 33.7 | 0.24 | 0.33 | 1.05 | -60.1 | 0.04 | -20.7 | -46.8 | -5.00 |
| falling vol excess IS | -5.4 | 19.7 | -0.19 | -0.27 | 0.95 | -31.6 | -0.17 | -11.9 | -26.9 | -2.94 |
| falling vol raw OOS | 6.8 | 16.2 | 0.49 | 0.70 | 1.09 | -23.3 | 0.29 | -5.1 | -11.1 | -2.43 |
| falling vol excess OOS | -8.1 | 10.8 | -0.73 | -1.00 | 0.85 | -25.9 | -0.31 | -4.5 | -6.9 | -1.74 |
| falling vol raw all | 4.3 | 27.7 | 0.29 | 0.40 | 1.07 | -60.1 | 0.07 | -20.7 | -46.8 | -4.03 |
| falling vol excess all | -6.6 | 16.6 | -0.33 | -0.47 | 0.92 | -41.8 | -0.16 | -11.9 | -26.9 | -2.47 |
| falling vol: invested days 95%, mean positions 55.5 |
| EW universe IS | 14.2 | 26.1 | 0.64 | 0.90 | 1.13 | -42.0 | 0.34 | -13.0 | -20.7 | -3.80 |
| EW universe OOS | 15.9 | 15.0 | 1.06 | 1.56 | 1.21 | -17.4 | 0.91 | -5.7 | -5.8 | -2.09 |
| EW universe all | 14.9 | 22.0 | 0.74 | 1.05 | 1.15 | -42.0 | 0.36 | -13.0 | -20.7 | -3.20 |

