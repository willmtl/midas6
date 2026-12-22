# ttt_3_market_similarity_full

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

Feature set: full (vix, dvix20, credit, dcredit20, curve, spy20, spy60, trend, rv20, rates60, breadth60, lead60).

Queries 348 (2020-01-02 .. 2026-11-27); feature history from 2016-09-09.

## Tests (non-overlapping queries; skill in %^2, tilt in % per h)

```
    item                                      test   d_is   t_is  d_oos  t_oos  d_all  t_all   nA  nB      p      q   pass
0      3          analog skill vs unconditional h5 -0.199 -0.820 -0.512 -2.140 -0.329 -1.907  347 NaN  0.057  0.283  False
1      3           analog tilt (long/short SPY) h5 -0.111 -0.605 -0.263 -1.405 -0.174 -1.321  347 NaN  0.187  0.560  False
2      3   regime bucket skill vs unconditional h5  0.004  0.048 -0.036 -0.367 -0.013 -0.192  347 NaN  0.848  0.949  False
3      3    regime bucket tilt (long/short SPY) h5  0.188  1.209 -0.194 -1.033  0.029  0.239  347 NaN  0.811  0.949  False
4      3         analog skill vs unconditional h20 -1.235 -0.823 -2.835 -2.098 -1.886 -1.807   86 NaN  0.071  0.283  False
5      3          analog tilt (long/short SPY) h20 -1.103 -1.491 -1.480 -1.938 -1.257 -2.349   86 NaN  0.019  0.226  False
6      3  regime bucket skill vs unconditional h20 -0.592 -0.304 -0.950 -1.129 -0.738 -0.614   86 NaN  0.539  0.924  False
7      3   regime bucket tilt (long/short SPY) h20 -0.189 -0.294 -0.827 -1.045 -0.449 -0.903   86 NaN  0.367  0.733  False
8      3         analog skill vs unconditional h60  4.968  0.860  5.425  0.489  5.147  0.941   28 NaN  0.347  0.733  False
9      3          analog tilt (long/short SPY) h60  0.249  0.093 -0.719 -0.213 -0.132 -0.064   28 NaN  0.949  0.949  False
10     3  regime bucket skill vs unconditional h60  2.775  0.313 -5.470 -0.663 -0.464 -0.075   28 NaN  0.941  0.949  False
11     3   regime bucket tilt (long/short SPY) h60  3.734  1.723 -4.147 -1.330  0.638  0.334   28 NaN  0.739  0.949  False
```

## Forecast accuracy (IC = corr(forecast, realized); hit = sign vs unconditional agrees; R2 vs unconditional %)

```
     h       forecast period    n     IC  hit_vs_unc  R2_oos_vs_unc
0    5         analog     IS  202  0.051      47.525         -2.978
1    5         analog    OOS  145 -0.042      48.276        -10.241
2    5  regime bucket     IS  202  0.051      48.515          0.064
3    5  regime bucket    OOS  145 -0.020      48.966         -0.724
4    5  unconditional     IS  202    NaN         NaN          0.000
5    5  unconditional    OOS  145    NaN         NaN          0.000
6   20         analog     IS   51 -0.026      37.255         -4.465
7   20         analog    OOS   35 -0.071      31.429        -14.029
8   20  regime bucket     IS   51  0.080      47.059         -2.142
9   20  regime bucket    OOS   35 -0.230      42.857         -4.703
10  20  unconditional     IS   51    NaN         NaN          0.000
11  20  unconditional    OOS   35    NaN         NaN          0.000
12  60         analog     IS   17  0.178      52.941          4.679
13  60         analog    OOS   11  0.680      54.545          5.859
14  60  regime bucket     IS   17  0.197      64.706          2.614
15  60  regime bucket    OOS   11 -0.167      36.364         -5.908
16  60  unconditional     IS   17    NaN         NaN          0.000
17  60  unconditional    OOS   11    NaN         NaN          0.000
```

## Calibration (weekly queries, overlapping): % of outcomes below the analog p10 / above p90 (10 = calibrated)

```
       h period    n  below_p10  above_p90  mean_fc  mean_y  corr
0      5     IS  202      21.29      21.29     0.24    0.26   NaN
1      5    OOS  145      10.34      25.52    -0.05    0.35   NaN
2     20     IS  202      15.35      24.75     0.68    1.04   NaN
3     20    OOS  142       9.86      16.20     0.26    1.36   NaN
4     60     IS  202      14.36      26.24     2.49    3.66   NaN
5     60    OOS  134       3.73      20.15     1.54    4.21   NaN
6  MAE20     IS  202      17.82        NaN    -2.41   -3.24 -0.26
7  MAE20    OOS  142       7.75        NaN    -2.90   -2.26 -0.11
```

## h20 tilt vs long SPY: tails (non-overlapping 20-session blocks)

```
                      n  mean   med    p5   p25   p75   p95    win  top5_share  mean_ex_top1
group                                                                                       
analog tilt h20 IS   51 -1.10 -2.48 -7.72 -4.43  0.02  8.84  25.49      -42.87         -1.40
analog tilt h20 OOS  35 -1.48 -2.27 -7.63 -3.80  1.09  5.29  28.57      -23.17         -1.88
long SPY h20 IS      51  1.07  1.94 -8.55 -2.24  4.47  7.96  68.63       44.26          0.81
long SPY h20 OOS     35  1.39  2.27 -5.59 -0.84  3.50  7.63  74.29       23.72          1.09
```

- IS: analog tilt Sharpe -0.74, Omega 0.60, n 51; long SPY Sharpe 0.72, Omega 1.65, n 51
- OOS: analog tilt Sharpe -1.16, Omega 0.44, n 35; long SPY Sharpe 1.08, Omega 2.13, n 35

## Example matches

### 2020-03-23 (mean distance 33.68)

Matches (date: SPY % at h5/h20/h60, 20-session adverse %):
```
              5   20    60  mae20
2016-09-14  1.4 -0.6   5.7   -0.6
2016-11-04  1.6  4.0   8.2    0.0
2017-01-03  0.2  0.5   4.5   -0.3
2017-02-10  1.6  1.8   3.5    0.0
2017-03-16 -1.3 -1.0   3.2   -1.9
2017-04-13  1.1  2.4   4.5   -0.5
2017-05-18  1.4  3.2   3.9    0.0
2017-07-07  1.3  2.3   4.8   -0.1
2017-08-18  0.7  3.4   6.6    0.0
2017-09-21  0.7  3.1   8.1   -0.2
2017-10-19  0.2  0.3   9.1   -0.7
2017-11-16  0.9  4.5   6.4    0.0
2017-12-21  0.5  5.9  -1.0   -0.2
2018-02-09  2.3  4.3   2.0    0.0
2018-03-26  1.1  1.2   5.7   -1.2
2018-05-03  2.6  3.3   6.2    0.0
2018-06-26  1.4  5.2   8.9    0.0
2018-08-06 -0.6  1.2  -4.8   -1.3
2018-09-06  1.1  0.5  -2.4    0.0
2018-10-29  2.7  2.5  -1.1   -1.7
2018-12-26  1.7  6.3  13.8   -1.6
2019-01-29  1.9  4.1  10.1    0.0
2019-03-25  1.7  4.0   5.2   -0.5
2019-05-02 -2.0 -6.6   2.8   -6.6
2019-06-04  1.9  6.1   3.9    0.0
2019-07-22  0.2 -3.3  -0.1   -5.4
2019-08-27  3.1  3.3   7.9    0.0
2019-10-09  2.1  5.1  10.6    0.0
2019-12-04  1.6  4.2   0.8    0.0
```
Distribution:
```
          h5    h20    h60
count  29.00  29.00  29.00
mean    1.15   2.46   4.73
10%     0.07  -0.65  -1.04
50%     1.39   3.17   4.85
90%     2.34   5.33   9.33
min    -2.02  -6.62  -4.81
```
### 2022-06-17 (mean distance 6.33)

Matches (date: SPY % at h5/h20/h60, 20-session adverse %):
```
              5    20    60  mae20
2016-09-14  1.4  -0.6   5.7   -0.6
2016-11-03  3.8   6.0   9.9    0.0
2016-12-30  0.5   1.1   5.4    0.0
2017-02-08  1.8   3.1   4.4    0.0
2017-04-12  0.9   2.8   4.7    0.0
2017-05-18  1.4   3.2   3.9    0.0
2017-07-06  1.4   2.2   4.7    0.0
2017-08-18  0.7   3.4   6.6    0.0
2017-10-25  0.8   1.9  11.3    0.0
2018-02-08  4.4   6.5   2.5    0.0
2018-04-11  1.1   2.3   5.0   -1.2
2018-05-17  0.3   2.4   5.1   -0.9
2018-06-27  1.7   3.9   7.9    0.0
2018-08-01  0.9   2.8  -5.6   -0.2
2018-09-10  0.6  -0.1  -6.2   -0.1
2018-10-11  0.1   0.7  -5.6   -4.4
2018-11-20  3.4  -8.6   5.3   -8.6
2018-12-21  6.8  12.5  19.7    0.0
2019-05-13  1.1   1.8   4.1   -3.1
2019-10-02  1.0   4.4  11.1   -0.7
2019-12-03  1.0   4.0  -3.1    0.0
2020-02-27  0.4 -14.0   1.5  -24.3
2020-09-24  1.6   5.2  12.4    0.0
2020-10-30  7.4  10.8  12.6    0.0
2021-03-04  2.7   6.3   9.8   -0.5
2021-05-12  1.2   3.4   8.1    0.0
2021-10-04  0.1   6.6  10.3    0.0
2021-12-20  3.1  -3.5  -3.7   -3.5
2022-01-25  5.5  -1.2  -1.4   -2.6
2022-02-23  1.7   5.5  -8.7   -2.8
```
Distribution:
```
          h5    h20    h60
count  30.00  30.00  30.00
mean    1.96   2.49   4.59
10%     0.39  -1.41  -5.62
50%     1.31   2.94   5.04
90%     4.55   6.52  11.45
min     0.11 -13.96  -8.75
```
### 2024-08-06 (mean distance 4.93)

Matches (date: SPY % at h5/h20/h60, 20-session adverse %):
```
              5    20    60  mae20
2016-11-04  1.6   4.0   8.2    0.0
2017-08-18  0.7   3.4   6.6    0.0
2018-02-09  2.3   4.3   2.0    0.0
2018-04-10  2.5   2.2   4.9   -0.4
2018-09-07  0.4   0.4  -5.8    0.0
2018-10-25  2.5   0.8   0.8   -0.8
2018-12-26  1.7   6.3  13.8   -1.6
2019-05-14  0.2   1.6   2.8   -3.7
2019-06-17 -0.1   2.3   3.5   -0.2
2019-08-06 -1.4   3.4   5.8   -1.4
2019-10-09  2.1   5.1  10.6    0.0
2020-01-28  1.9  -8.9 -12.9   -8.9
2020-03-02 -3.9 -13.6   1.5  -25.3
2020-09-24  1.6   5.2  12.4    0.0
2020-10-29  7.2  10.9  16.1    0.0
2021-02-01  2.3  -0.0  10.5   -0.3
2021-07-20  1.0   1.1   2.2    0.0
2021-08-20  1.1  -2.7   5.3   -2.7
2021-09-21 -0.8   3.3   6.5   -2.1
2021-12-06 -1.1   0.4  -7.4   -2.5
2022-01-28 -0.6  -4.4  -7.0   -6.2
2022-03-02 -2.3   4.0  -4.4   -4.5
2022-09-07 -2.6  -6.4   2.0  -10.4
2023-01-04  4.6   8.7   8.7    0.0
2023-02-13 -3.4  -5.7   0.3   -6.6
2023-03-14  1.1   6.6  10.9    0.0
2023-05-05  0.1   3.7   9.2   -0.6
2023-08-18  0.8   1.1   2.5   -0.6
2023-10-04  2.2   1.5  11.8   -3.3
2024-04-22 -0.7   5.1   8.9   -1.0
```
Distribution:
```
          h5    h20    h60
count  30.00  30.00  30.00
mean    0.70   1.45   4.35
10%    -2.37  -5.74  -5.89
50%     0.88   2.25   5.07
90%     2.48   6.35  11.85
min    -3.94 -13.65 -12.85
```
### 2026-11-27 (mean distance 3.41)

Matches (date: SPY % at h5/h20/h60, 20-session adverse %):
```
              5    20    60  mae20
2018-02-08  4.4   6.5   2.5    0.0
2018-04-10  2.5   2.2   4.9   -0.4
2018-11-01  2.2   2.7  -0.1   -3.2
2018-12-10 -3.4  -1.4   6.0  -10.8
2019-01-10  2.9   4.5  11.4   -0.6
2019-05-14  0.2   1.6   2.8   -3.7
2020-02-27  0.4 -14.0   1.5  -24.3
2020-10-30  7.4  10.8  12.6    0.0
2021-03-05  3.8   6.7  10.5    0.0
2021-05-13 -0.4   2.1   6.6   -1.4
2021-10-05  0.1   6.9   9.6   -0.3
2021-12-20  3.1  -3.5  -3.7   -3.5
2022-02-15 -4.1  -1.2  -9.8   -6.8
2022-03-17  1.8  -1.5 -15.9   -1.5
2022-05-04 -5.2  -0.8  -1.0   -5.9
2022-06-03 -8.9  -6.5  -3.6  -11.0
2022-07-08 -0.6   7.5  -1.2   -1.6
2022-09-02  0.6  -2.9   4.8   -8.2
2022-10-03 -5.4   1.7   1.9   -5.7
2022-12-29  1.4   6.3   5.3   -0.8
2023-02-28  1.1   2.1   5.4   -2.4
2024-04-19  2.1   6.1  11.0    0.0
2024-08-07  4.2   1.8   7.9    0.0
2025-03-14  1.5  -4.7   6.4  -12.2
2025-04-24  2.9   5.2  15.5    0.0
2025-11-21  1.9   3.2   2.3    0.0
2026-01-21  0.7   0.1   3.1   -1.6
2026-03-03 -1.3  -4.1  10.7   -7.5
2026-03-31  3.8   9.7  13.4    0.0
2026-07-30  3.5   3.0   2.7    0.0
```
Distribution:
```
          h5    h20    h60
count  30.00  30.00  30.00
mean    0.78   1.67   4.12
10%    -4.21  -4.16  -3.63
50%     1.47   2.07   4.82
90%     3.89   6.92  11.54
min    -8.93 -13.96 -15.89
```

