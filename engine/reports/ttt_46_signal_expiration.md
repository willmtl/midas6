# ttt_46_signal_expiration

Item 46, signal expiration. Timestamped signals available locally: the swing-dip study's trade list
(engine/.cache/swing_entry.csv, entry 'k0' = the study's first executable entry close d_in, exit close d_out; rules
'2nd dip < 35/30 + 4% day' and 'RSI first < 25', 2017-2026, top-500 names). Replay each trade entering 0, 1, 3, 5 and 10
sessions later. Primary: exit fixed at the original d_out (a signal whose delay reaches d_out expires, counted). Variant:
constant holding period (original length, shifted). Return in excess of the EW live universe, 10 bp round trip. Paired
difference vs delay 0, monthly clustered by original entry month; IS = entries 2020-2023, OOS 2024+ (2017-19 shown too).

Trades: 455 ({'BUY 2nd dip < 35 + 4% day': 276, 'BUY RSI first < 25': 139, 'BUY 2nd dip < 30 + 4% day': 40}).

## Paired tests (excess %, per trade, monthly-clustered)

```
   item                            test   d_is   t_is  d_oos  t_oos  d_all  t_all   nA  nB      p      q   pass
0    46   fixed exit: delay 1 - delay 0  0.281  0.464 -0.295 -0.818  0.025  0.067  366 NaN  0.946  0.946  False
1    46   fixed exit: delay 3 - delay 0  0.314  0.387 -0.733 -0.943 -0.151 -0.266  351 NaN  0.790  0.946  False
2    46   fixed exit: delay 5 - delay 0  0.698  0.940  0.360  0.240  0.547  0.707  343 NaN  0.479  0.946  False
3    46  fixed exit: delay 10 - delay 0  3.011  2.202  0.579  0.431  1.930  1.987  306 NaN  0.047  0.376  False
4    46   const hold: delay 1 - delay 0 -0.114 -0.141 -0.039 -0.041 -0.080 -0.132  371 NaN  0.895  0.946  False
5    46   const hold: delay 3 - delay 0 -0.979 -1.355 -1.385 -1.032 -1.159 -1.629  371 NaN  0.103  0.413  False
6    46   const hold: delay 5 - delay 0 -0.710 -0.529  0.321  0.144 -0.252 -0.205  371 NaN  0.837  0.946  False
7    46  const hold: delay 10 - delay 0 -0.771 -0.435  0.726  0.298 -0.106 -0.073  371 NaN  0.942  0.946  False
```

## Excess per trade by delay (net 10 bp; t = monthly-clustered level)

```
          mode  delay   period    n  expired  mean  median    win     p5    p95     t
0   fixed exit      0  2017-19   84        0  1.11    1.51  61.90 -21.03  19.12 -0.24
1   fixed exit      0       IS  279        0  0.95    1.14  55.56 -18.10  19.65 -0.12
2   fixed exit      0      OOS   92        0  3.09    3.30  60.87 -10.18  17.16  2.16
3   fixed exit      1  2017-19   84        0  0.96    1.51  60.71 -16.75  18.51 -0.36
4   fixed exit      1       IS  275        4  0.76    1.16  53.82 -16.23  17.27 -0.02
5   fixed exit      1      OOS   91        1  3.25    3.47  64.84 -10.85  18.45  1.94
6   fixed exit      3  2017-19   83        1  1.19    1.30  61.45 -15.22  16.50 -0.25
7   fixed exit      3       IS  263       16  0.34   -0.10  48.29 -15.77  17.46 -0.05
8   fixed exit      3      OOS   88        4  2.73    2.72  65.91 -13.10  19.12  1.32
9   fixed exit      5  2017-19   82        2  1.35    1.27  58.54 -14.80  16.75 -0.28
10  fixed exit      5       IS  257       22  0.15    0.01  50.58 -16.04  15.16 -0.07
11  fixed exit      5      OOS   86        6  3.42    2.56  63.95 -13.39  19.46  1.31
12  fixed exit     10  2017-19   78        6  1.27    0.94  61.54 -11.09  13.83 -1.00
13  fixed exit     10       IS  227       52  0.47    0.49  54.63 -10.36  11.95  0.85
14  fixed exit     10      OOS   79       13  1.02    0.40  55.70  -9.28  12.88  1.21
15  const hold      0  2017-19   84        0  1.11    1.51  61.90 -21.03  19.12 -0.24
16  const hold      0       IS  279        0  0.95    1.14  55.56 -18.10  19.65 -0.12
17  const hold      0      OOS   92        0  3.09    3.30  60.87 -10.18  17.16  2.16
18  const hold      1  2017-19   84        0  0.56    0.95  58.33 -18.95  19.07 -0.73
19  const hold      1       IS  279        0  0.15    0.38  53.05 -17.17  15.89 -0.16
20  const hold      1      OOS   92        0  3.83    3.54  67.39 -11.51  19.68  1.78
21  const hold      3  2017-19   84        0  0.85    1.10  52.38 -18.54  15.74 -0.38
22  const hold      3       IS  279        0 -1.06   -0.78  44.44 -17.14  16.68 -0.86
23  const hold      3      OOS   92        0  3.34    2.99  61.96 -13.86  19.94  0.76
24  const hold      5  2017-19   84        0  1.34    1.34  57.14 -16.26  19.59 -0.13
25  const hold      5       IS  279        0 -0.39   -0.89  48.03 -16.71  18.44 -0.44
26  const hold      5      OOS   92        0  4.33    2.53  58.70 -15.04  27.84  1.12
27  const hold     10  2017-19   84        0  0.83    0.96  53.57 -16.45  18.55 -0.02
28  const hold     10       IS  279        0 -0.38   -0.91  46.24 -16.81  16.19 -0.52
29  const hold     10      OOS   92        0  2.87    1.33  56.52 -15.81  21.52  1.28
```

