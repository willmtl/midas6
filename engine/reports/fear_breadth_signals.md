Fear and breadth signals for the put delta / pullback10 (RESEARCH_LOG TODO 2026-12-21 untested ideas, item 5), 2020-03..2026.
Sources reachable here: breadth = % of the point-in-time top-100 (swing_scanner.pit_top, DB candles, delisted names included)
above their 50d / 200d SMA; Yahoo ^VIX / ^VIX3M (term ratio), ^VVIX, ^SKEW. Not reachable: CBOE equity put/call (free file ends
2019-10), AAII (403), NAAIM (no file link). Signals known at the close d: level extremes (expanding 20/80% quantiles of the past
only, from 2015) and 1-day / 5-day changes. Targets on QQQ: next 5-session return, and the worst low of the next 5 sessions vs
the close (put risk: P(drop > 3%)). Pass = same sign and |t| > 2 in both halves (2020-03..2023-06 | 2023-07+) and BH q < 0.10.
  cd backend && deck-stack exec backend -- env PYTHONPATH=/app python fear_breadth_signals.py
```
sessions 1706, tests 108, pass 9; single-half |t|>2: h1 31, h2 27 (chance ~5 each); both halves same sign |t|>2 before BH: 9
effect = on minus off (pts of %; for P(low5) a probability difference)
         signal            target     h1     t1  n1     h2     t2  n2    all      t   n     p    bh  pass
 breadth200 low     P(low5 < -3%)  0.267  7.880 304  0.173  3.680 119  0.245  9.139 423 0.000 0.000  True
 breadth200 low next 5d worst low -1.460 -7.207 304 -0.939 -3.091 119 -1.361 -8.252 423 0.000 0.000  True
  breadth50 low next 5d worst low -1.318 -5.322 228 -0.930 -3.571 139 -1.228 -6.743 367 0.000 0.000  True
        vix low next 5d worst low    NaN    NaN   0  0.803  4.742  51  1.062  6.516  51 0.000 0.000 False
       vix high     P(low5 < -3%)  0.159  4.997 403  0.124  2.231  79  0.164  6.509 482 0.000 0.000  True
  breadth50 low     P(low5 < -3%)  0.191  5.096 228  0.130  3.027 139  0.178  6.293 367 0.000 0.000  True
       vix high next 5d worst low -0.891 -4.946 403 -0.575 -1.866  79 -0.927 -6.181 482 0.000 0.000 False
  vix_term high next 5d worst low -1.239 -4.655 180 -0.950 -3.785 161 -1.123 -6.092 341 0.000 0.000  True
  vix_term high     P(low5 < -3%)  0.184  4.469 180  0.123  3.068 161  0.158  5.466 341 0.000 0.000  True
      skew high next 5d worst low  0.822  4.899 285  0.087  0.604 481  0.533  4.786 766 0.000 0.000 False
      skew high     P(low5 < -3%) -0.123 -3.813 285 -0.052 -1.794 481 -0.101 -4.730 766 0.000 0.000 False
       vvix low     P(low5 < -3%) -0.044 -1.002 122 -0.153 -5.322 177 -0.115 -4.560 299 0.000 0.000 False
breadth200 high next 5d worst low  0.818  4.766 161  0.525  2.808  68  0.567  4.509 229 0.000 0.000  True
   skew 5d rise next 5d worst low  0.757  3.973 140  0.219  1.541 233  0.515  4.483 373 0.000 0.000 False
    vix 5d rise next 5d worst low -0.778 -3.062 196 -0.607 -2.635 169 -0.727 -4.191 365 0.000 0.000  True
        vix low     P(low5 < -3%)    NaN    NaN   0 -0.139 -3.116  51 -0.179 -4.128  51 0.000 0.000 False
      vvix high next 5d worst low -0.395 -2.153 385 -0.485 -1.707 104 -0.594 -4.102 489 0.000 0.000 False
       skew low     P(low5 < -3%)  0.113  2.901 204    NaN    NaN   0  0.147  4.073 204 0.000 0.000 False
       skew low next 5d worst low -0.681 -2.876 204    NaN    NaN   0 -0.908 -4.045 204 0.000 0.000 False
    vix 1d fall     P(low5 < -3%)  0.106  2.827 223  0.060  1.499 147  0.098  3.553 370 0.000 0.002 False
   skew 5d rise     P(low5 < -3%) -0.131 -3.391 140 -0.031 -0.995 233 -0.084 -3.447 373 0.001 0.003 False
       vvix low next 5d worst low  0.034  0.156 122  0.623  4.488 177  0.427  3.431 299 0.001 0.003 False
      vvix high     P(low5 < -3%)  0.039  1.200 385  0.090  1.870 104  0.083  3.364 489 0.001 0.004 False
breadth200 high     P(low5 < -3%) -0.130 -3.522 161 -0.089 -1.939  68 -0.092 -3.230 229 0.001 0.006 False
       vix high       next 5d ret  0.415  1.681 403  1.824  4.119  77  0.637  3.106 480 0.002 0.008 False
  breadth200 low / P(low5 < -3%) 2020-23: on n 304 q10/50/90 [0.0, 0.0, 1.0] | off [0.0, 0.0, 1.0]
  breadth200 low / P(low5 < -3%) 2023-07+: on n 119 q10/50/90 [0.0, 0.0, 1.0] | off [0.0, 0.0, 1.0]
  breadth200 low / next 5d worst low 2020-23: on n 304 q10/50/90 [-7.46, -2.82, -0.1] | off [-4.63, -1.44, 0.04]
  breadth200 low / next 5d worst low 2023-07+: on n 119 q10/50/90 [-6.47, -2.11, 0.44] | off [-4.22, -1.39, 0.05]
  breadth50 low / next 5d worst low 2020-23: on n 228 q10/50/90 [-7.86, -2.67, 0.04] | off [-4.81, -1.68, 0.02]
  breadth50 low / next 5d worst low 2023-07+: on n 139 q10/50/90 [-6.11, -2.12, 0.17] | off [-4.23, -1.4, 0.12]
  vix high / P(low5 < -3%) 2020-23: on n 403 q10/50/90 [0.0, 0.0, 1.0] | off [0.0, 0.0, 1.0]
  vix high / P(low5 < -3%) 2023-07+: on n 79 q10/50/90 [0.0, 0.0, 1.0] | off [0.0, 0.0, 1.0]
  breadth50 low / P(low5 < -3%) 2020-23: on n 228 q10/50/90 [0.0, 0.0, 1.0] | off [0.0, 0.0, 1.0]
  breadth50 low / P(low5 < -3%) 2023-07+: on n 139 q10/50/90 [0.0, 0.0, 1.0] | off [0.0, 0.0, 1.0]
  vix_term high / next 5d worst low 2020-23: on n 180 q10/50/90 [-7.16, -2.76, -0.18] | off [-5.05, -1.68, 0.04]
  vix_term high / next 5d worst low 2023-07+: on n 161 q10/50/90 [-6.46, -2.11, 0.31] | off [-4.16, -1.38, 0.05]
  vix_term high / P(low5 < -3%) 2020-23: on n 180 q10/50/90 [0.0, 0.0, 1.0] | off [0.0, 0.0, 1.0]
  vix_term high / P(low5 < -3%) 2023-07+: on n 161 q10/50/90 [0.0, 0.0, 1.0] | off [0.0, 0.0, 1.0]
  breadth200 high / next 5d worst low 2020-23: on n 161 q10/50/90 [-3.99, -1.44, 0.04] | off [-5.89, -2.08, 0.02]
  breadth200 high / next 5d worst low 2023-07+: on n 68 q10/50/90 [-3.52, -1.03, -0.05] | off [-4.76, -1.51, 0.15]
  vix 5d rise / next 5d worst low 2020-23: on n 196 q10/50/90 [-7.14, -2.37, 0.25] | off [-5.14, -1.76, -0.01]
  vix 5d rise / next 5d worst low 2023-07+: on n 169 q10/50/90 [-5.59, -1.7, 0.21] | off [-4.26, -1.45, 0.09]
```
