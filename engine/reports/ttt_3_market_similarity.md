# ttt_3_market_similarity

Item 3, historical market similarity (analog sessions). Daily market state at the close of d, 12 features: VIX level and
20-session change, BAA-10y credit spread level and 20-session change, 10y-3m curve (FRED, lagged one session: published
the next morning), IEF 60-session return (rates), SPY 20/60-session return, SPY vs its 200-session average, SPY 20-session
realized vol, RSP-SPY 60-session (breadth proxy), XLY-XLP 60-session (cyclical vs defensive leadership).
SET=long (default): SPY/QQQ data.bars 1999+, IEF/RSP/XLY/XLP replaced by 60-session curve change and QQQ-SPY (no long history); SET=full: all 12 features from DB closes 2015-11+ (short pool). Cut at 2026-11-30.
Query = every 5th session 2020+. Pool = sessions whose 60-session outcome is complete at the query (s + 61 <= q).
Features z-scored on the pool only. K = 30 nearest (Euclidean), greedy, at least 20 sessions apart (one per episode).
Outcome = SPY close(q+1) -> close(q+1+h), h = 5/20/60, plus the 20-session adverse move (min close / entry - 1).
Baselines: unconditional = pool mean; regime bucket = pool mean of the same VIX bucket (<15/15-20/20-30/30+) x SPY above /
below its 200-session average. Skill = squared error of the unconditional forecast minus squared error of the forecast
(> 0 = better). Tilt = sign(forecast - unconditional) x realized (long/short SPY timing, % per h). Tests use non-
overlapping queries (step h) in each half; IS 2020-23, OOS 2024+; pass = same sign, |t| > 2 both halves, BH q < 0.10.

Feature set: long (vix, dvix20, credit, dcredit20, curve, spy20, spy60, trend, rv20, dcurve60, growth60).

Queries 348 (2020-01-02 .. 2026-11-27); feature history from 1999-12-21.

## Tests (non-overlapping queries; skill in %^2, tilt in % per h)

```
    item                                      test    d_is   t_is   d_oos  t_oos  d_all  t_all   nA  nB      p      q   pass
0      3          analog skill vs unconditional h5  -0.378 -1.245   0.026  0.137 -0.209 -1.079  347 NaN  0.280  0.704  False
1      3           analog tilt (long/short SPY) h5  -0.221 -1.205   0.010  0.050 -0.125 -0.940  347 NaN  0.347  0.704  False
2      3   regime bucket skill vs unconditional h5  -0.047 -0.585  -0.053 -0.861 -0.050 -0.931  347 NaN  0.352  0.704  False
3      3    regime bucket tilt (long/short SPY) h5   0.066  0.360  -0.027 -0.146  0.027  0.202  347 NaN  0.840  0.916  False
4      3         analog skill vs unconditional h20  -0.701 -0.429  -0.759 -0.698 -0.725 -0.684   86 NaN  0.494  0.753  False
5      3          analog tilt (long/short SPY) h20   0.224  0.296  -0.604 -0.758 -0.113 -0.204   86 NaN  0.838  0.916  False
6      3  regime bucket skill vs unconditional h20   1.456  1.184  -2.223 -1.730 -0.041 -0.045   86 NaN  0.964  0.964  False
7      3   regime bucket tilt (long/short SPY) h20   0.360  0.516  -1.956 -2.678 -0.583 -1.119   86 NaN  0.263  0.704  False
8      3         analog skill vs unconditional h60   3.698  0.693   5.143  0.865  4.266  1.086   28 NaN  0.277  0.704  False
9      3          analog tilt (long/short SPY) h60   1.606  0.614   5.011  1.701  2.944  1.504   28 NaN  0.133  0.704  False
10     3  regime bucket skill vs unconditional h60  10.708  1.066 -27.097 -1.496 -4.144 -0.422   28 NaN  0.673  0.898  False
11     3   regime bucket tilt (long/short SPY) h60   1.574  0.608  -5.864 -2.107 -1.348 -0.671   28 NaN  0.502  0.753  False
```

## Forecast accuracy (IC = corr(forecast, realized); hit = sign vs unconditional agrees; R2 vs unconditional %)

```
     h       forecast period    n     IC  hit_vs_unc  R2_oos_vs_unc
0    5         analog     IS  202 -0.041      43.069         -5.595
1    5         analog    OOS  145  0.126      51.034          0.515
2    5  regime bucket     IS  202 -0.027      49.505         -0.692
3    5  regime bucket    OOS  145 -0.093      53.103         -1.059
4    5  unconditional     IS  202    NaN         NaN          0.000
5    5  unconditional    OOS  145    NaN         NaN          0.000
6   20         analog     IS   51  0.011      50.980         -2.496
7   20         analog    OOS   35  0.055      40.000         -3.634
8   20  regime bucket     IS   51  0.243      52.941          5.185
9   20  regime bucket    OOS   35 -0.454      34.286        -10.647
10  20  unconditional     IS   51    NaN         NaN          0.000
11  20  unconditional    OOS   35    NaN         NaN          0.000
12  60         analog     IS   17  0.260      52.941          3.474
13  60         analog    OOS   11  0.439      54.545          5.175
14  60  regime bucket     IS   17  0.335      58.824         10.060
15  60  regime bucket    OOS   11 -0.674      36.364        -27.267
16  60  unconditional     IS   17    NaN         NaN          0.000
17  60  unconditional    OOS   11    NaN         NaN          0.000
```

## Calibration (weekly queries, overlapping): % of outcomes below the analog p10 / above p90 (10 = calibrated)

```
       h period    n  below_p10  above_p90  mean_fc  mean_y  corr
0      5     IS  202      15.84      19.31     0.21    0.22   NaN
1      5    OOS  145      10.34      21.38     0.04    0.33   NaN
2     20     IS  202      13.86      24.75     0.43    0.91   NaN
3     20    OOS  142       9.86      19.72     0.26    1.27   NaN
4     60     IS  202      14.85      31.19     1.13    3.27   NaN
5     60    OOS  134       4.48      19.40     1.07    3.91   NaN
6  MAE20     IS  202      16.34        NaN    -2.74   -3.31 -0.14
7  MAE20    OOS  142      10.56        NaN    -2.67   -2.30 -0.04
```

## h20 tilt vs long SPY: tails (non-overlapping 20-session blocks)

```
                      n  mean   med    p5   p25   p75   p95    win  top5_share  mean_ex_top1
group                                                                                       
analog tilt h20 IS   51  0.22  0.33 -7.96 -3.74  4.17  8.32  50.98      210.90         -0.05
analog tilt h20 OOS  35 -0.60 -1.75 -6.93 -3.39  2.85  5.97  40.00      -54.48         -0.96
long SPY h20 IS      51  0.95  1.94 -8.55 -2.43  4.28  7.96  68.63       49.99          0.69
long SPY h20 OOS     35  1.30  2.05 -5.67 -0.85  3.50  7.63  74.29       25.41          1.00
```

- IS: analog tilt Sharpe 0.15, Omega 1.11, n 51; long SPY Sharpe 0.63, Omega 1.56, n 51
- OOS: analog tilt Sharpe -0.45, Omega 0.73, n 35; long SPY Sharpe 1.01, Omega 2.03, n 35

## Example matches

### 2020-03-23 (mean distance 14.61)

Matches (date: SPY % at h5/h20/h60, 20-session adverse %):
```
               5    20    60  mae20
2000-04-17   1.4   0.5   4.7   -4.4
2000-10-13   1.7  -1.9  -4.3   -2.8
2001-03-22   1.9   6.8   6.4   -3.6
2001-09-21   3.5   8.7  14.2    0.0
2002-06-25  -2.3 -14.0 -13.7  -18.2
2002-07-24   5.7  15.1   5.5   -0.3
2002-10-09   9.5  12.6  15.0    0.0
2003-02-13  -0.4   3.1  12.5   -4.3
2007-08-16   2.5   2.3  -0.7   -0.7
2007-11-27   1.1   0.4  -6.0   -1.4
2008-01-23   1.8   0.5   2.6   -1.4
2008-03-18   1.9   5.2   4.5    0.0
2008-07-16   0.2   3.5 -29.3   -1.2
2008-09-29 -13.8 -19.2 -25.3  -27.6
2008-10-27   7.1  -8.6 -10.8  -19.5
2008-12-04   1.2   6.3 -21.8   -2.0
2009-03-10  10.0  13.6  30.2    0.0
2010-05-21  -0.2   1.7   1.9   -2.1
2010-07-01   5.7  10.3  12.2    0.0
2011-08-22   4.5   0.2   6.6   -0.4
2011-10-04   5.5   8.4   9.7    0.0
2011-11-28   5.2   4.0  14.3    0.0
2012-06-04   3.0   6.5   9.6    0.0
2014-10-16   4.2   8.4   6.6    0.0
2015-08-25   0.5  -0.8   7.2   -1.4
2016-01-19   1.3   3.5  11.9   -1.5
2016-06-27   3.2   6.6   6.9    0.0
2018-02-09   2.3   4.3   1.6    0.0
2018-10-29   2.7   2.5  -1.6   -1.7
2018-12-26   1.7   6.3  13.3   -1.6
```
Distribution:
```
          h5    h20    h60
count  30.00  30.00  30.00
mean    2.43   3.22   2.80
10%    -0.19  -2.57 -14.49
50%     2.11   3.73   5.95
90%     5.84  10.56  14.19
min   -13.76 -19.17 -29.31
```
### 2022-06-17 (mean distance 3.05)

Matches (date: SPY % at h5/h20/h60, 20-session adverse %):
```
               5    20    60  mae20
2000-10-17   1.5   4.0  -1.0    0.0
2000-11-20  -1.4  -6.7  -5.2   -6.7
2001-07-25   1.9  -3.1  -8.1   -3.8
2001-09-07 -11.6  -0.5   3.9  -11.6
2001-10-31   3.8   5.1   3.1    0.0
2002-02-22   3.9   1.9  -2.5   -0.3
2002-06-04  -2.9  -9.6 -12.8  -10.1
2002-07-03  -7.5 -12.6 -17.6  -19.5
2002-08-01   5.2   5.7   3.2   -3.5
2002-09-12  -5.9  -6.1  -0.2  -12.9
2003-01-24   1.2  -0.9   8.2   -3.6
2003-02-24  -2.0   3.6   9.7   -4.7
2003-03-31   2.5   6.8  14.8    0.0
2008-01-08  -2.4  -4.6  -2.4   -6.9
2008-02-11   0.7  -2.7   3.1   -5.2
2008-07-02  -2.0  -0.1 -11.8   -4.2
2008-08-04   0.8  -0.4 -27.5   -1.1
2008-09-15  -2.9 -18.2 -26.2  -27.5
2010-07-02   6.6   9.1  11.3    0.0
2010-08-26   3.8   6.9  12.5   -1.5
2011-08-04  -1.6  -1.9   4.5   -6.5
2011-09-30   8.8  14.2  13.6    0.0
2011-11-23   7.3   8.6  17.4    0.0
2015-09-29   4.1   9.0   7.3    0.0
2016-01-21   1.7   2.2  10.2   -4.0
2018-04-09   1.9   0.7   3.0   -1.0
2018-11-20   3.4  -9.2   4.7   -9.2
2018-12-21   6.8  12.5  19.2    0.0
2022-01-21   2.3  -2.3   1.1   -2.3
2022-02-23   1.7   5.2  -9.0   -2.8
```
Distribution:
```
          h5    h20    h60
count  30.00  30.00  30.00
mean    0.98   0.56   0.88
10%    -3.21  -9.22 -13.24
50%     1.70   0.27   3.09
90%     6.62   9.04  13.68
min   -11.60 -18.22 -27.49
```
### 2024-08-06 (mean distance 4.06)

Matches (date: SPY % at h5/h20/h60, 20-session adverse %):
```
              5    20    60  mae20
2000-04-17  1.4   0.5   4.7   -4.4
2000-10-13  1.7  -1.9  -4.3   -2.8
2006-06-14 -1.3  -2.1   3.4   -2.1
2007-03-06 -0.2   3.1  10.4   -0.9
2007-08-13  1.3   3.4   3.4   -1.4
2007-11-13 -4.1   0.9  -8.6   -4.6
2010-05-24  2.3   1.3   0.1   -2.2
2011-03-17  2.8   3.4   1.2    0.0
2011-08-05  7.4   4.2   8.7    0.0
2012-06-04  3.0   6.5   9.6    0.0
2014-10-16  4.2   8.4   6.6    0.0
2014-12-17  0.8  -2.3   1.8   -3.8
2015-08-26 -1.9  -3.2   5.0   -3.8
2016-06-27  3.2   6.6   6.9    0.0
2018-02-09  2.3   4.3   1.6    0.0
2018-03-26  1.1   1.2   5.2   -1.2
2018-10-25  2.5   0.8   0.2   -0.8
2018-12-26  1.7   6.3  13.3   -1.6
2019-05-14  0.2   1.6   2.3   -3.7
2019-08-06 -1.4   3.4   5.3   -1.4
2020-03-02 -3.9 -14.2   0.9  -25.7
2020-09-11 -3.4   4.1   9.4   -4.7
2020-10-29  7.2  10.9  15.6    0.0
2021-01-28  4.8   5.3  12.8    0.0
2021-12-06 -1.1   0.0  -7.7   -2.8
2022-01-28 -0.6  -4.4  -7.3   -6.2
2022-03-08  1.9   4.5  -3.9   -2.4
2022-04-27 -3.3  -5.3  -8.6   -9.0
2022-10-13  4.7  11.4  10.6    0.0
2023-03-14  0.7   6.2  10.4    0.0
```
Distribution:
```
          h5    h20    h60
count  30.00  30.00  30.00
mean    1.14   2.16   3.64
10%    -3.28  -3.34  -7.30
50%     1.37   3.21   4.06
90%     4.67   6.74  10.82
min    -4.06 -14.15  -8.63
```
### 2026-11-27 (mean distance 2.24)

Matches (date: SPY % at h5/h20/h60, 20-session adverse %):
```
              5    20    60  mae20
2000-05-03 -0.4   4.3   0.8   -2.8
2000-09-27 -0.6  -5.7  -9.7   -8.2
2000-10-27  2.3  -4.9  -3.3   -6.0
2006-06-14 -1.3  -2.1   3.4   -2.1
2007-03-06 -0.2   3.1  10.4   -0.9
2007-08-10 -0.4   1.6   4.7   -2.9
2007-11-15 -3.3  -0.5  -7.3   -3.3
2011-11-28  5.2   4.0  14.3    0.0
2014-10-17  3.1   7.4   4.6    0.0
2015-09-15 -3.3  -0.4   2.8   -6.1
2016-06-28  1.4   4.9   4.5    0.0
2018-02-14  0.6   0.4  -0.0   -2.0
2018-04-10  2.5   2.2   4.4   -0.4
2018-10-30  3.8   1.2  -1.1   -2.7
2018-12-10 -3.4  -2.0   5.4  -11.3
2019-06-04  1.9   5.6   3.4    0.0
2019-08-15 -1.4   3.9   6.8   -1.4
2020-02-27  0.4 -14.5   1.0  -24.7
2020-09-24  1.6   5.2  11.9    0.0
2021-10-05  0.1   6.9   9.2   -0.3
2021-12-03  1.7   4.1  -5.0   -0.8
2022-02-15 -4.1  -1.2 -10.0   -6.8
2022-05-04 -5.2  -0.8  -1.4   -5.9
2022-10-18  3.7   7.3   7.9   -0.8
2024-08-09  4.9   2.9   8.1    0.0
2025-03-14  1.2  -4.9   6.0  -12.5
2025-04-15  4.0  12.3  18.4   -2.2
2025-11-21  1.9   2.9   2.0    0.0
2026-03-03 -1.3  -4.4  10.4   -7.8
2026-03-31  3.8   9.7  13.1    0.0
```
Distribution:
```
          h5    h20    h60
count  30.00  30.00  30.00
mean    0.64   1.61   3.86
10%    -3.33  -4.88  -5.26
50%     0.92   2.53   4.47
90%     3.85   7.32  12.02
min    -5.19 -14.46 -10.05
```

