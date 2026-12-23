QQQ vs SPY divergence, wider search (follow-up to discrepancy_signals.py, where nothing predicted the QQQ-SPY spread).
Yahoo daily 2004+ (more episodes than the DB's 2017+). Target: the beta-adjusted residual of QQQ on SPY (252d beta, lagged)
summed over the next 10 / 20 sessions, signed (+ = QQQ beats), its size, and the opposite-sign event (QQQ and SPY move opposite
ways over the next 10 sessions with |gap| > 1.5%). Signals known at the close d, quantiles expanding over the past only (from 2006):
  trend    spread momentum 20/60/120d top/bottom 20%, log(QQQ/SPY) above its 50d / 200d SMA, 10d/20d residual z > 2 / < -2
  semis    SMH residual on QQQ, 10d z > 2 / < -2 (semis leading tech)
  macro    10y yield (^TNX) 20d change, dollar (DX-Y.NYB) 20d change, credit HYG/IEF 20d change (2008+): top/bottom 20%
  vol      VXN - VIX 5d change top/bottom 20%, VIX level top 20% (regime)
  gaps     5d sum of the overnight gap spread (QQQ open/prev close - SPY's), top/bottom 20%
  concen   QQQ - QQEW 60d gap top/bottom 20% (2007+)
  calendar earnings season: sessions 15..40 calendar days after a quarter end
Stats: on minus off by OLS with Newey-West errors (lag = horizon); halves 2006..2015 | 2016+; pass = same sign, |t| > 2 in both
halves, BH q < 0.10. Intraday rows (4h bars, 2021-08+): halves 2022-08..2024-06 | 2024-07+. Tails of passers. Episodes: 20d residual z first crosses 2.5; precision of each passing signal's onsets.
  cd backend && deck-stack exec backend -- python qqq_spy_divergence.py
```
sessions 5276, tests 140, pass 4; effect = on minus off (residual in %, event as share)
                                               signal              target     h1     t1  n1     h2     t2  n2    all      t    n     p    bh  pass
combo >=2 of VIX top, mom120 top, overnight 5d bottom      |next10 resid|  0.576  5.453 407  0.665  3.551 355  0.617  5.899  762 0.000 0.000  True
                                          vol VIX top      |next10 resid|  0.554  5.471 627  0.479  2.911 472  0.515  5.639 1099 0.000 0.000  True
                                     trend mom120 top      |next10 resid|  0.360  2.680 486  0.389  2.617 600  0.375  3.691 1086 0.000 0.010  True
                                   trend resid20 z<-2 opposite sign >1.5% -0.036 -1.474  39 -0.055 -7.650  40 -0.046 -3.476   79 0.001 0.016 False
                                      trend mom60 top      |next10 resid|  0.214  1.903 428  0.464  2.930 530  0.350  3.443  958 0.001 0.016 False
                             gaps overnight 5d bottom      |next10 resid|  0.184  2.446 477  0.168  2.226 614  0.175  3.261 1091 0.001 0.026  True
combo >=2 of VIX top, mom120 top, overnight 5d bottom opposite sign >1.5%  0.047  2.329 407  0.028  1.337 355  0.039  2.643  762 0.008 0.137 False
                                   semis SMH/QQQ z<-2      |next10 resid|  0.674  2.723  69  0.259  0.910  37  0.526  2.639  106 0.008 0.137 False
                                     trend mom120 top opposite sign >1.5%  0.036  1.600 486  0.044  2.066 600  0.040  2.582 1086 0.010 0.137 False
                                gaps overnight 5d top        next20 resid -0.264 -1.203 422 -0.455 -2.343 511 -0.371 -2.555  933 0.011 0.137 False
                                      trend mom60 top opposite sign >1.5%  0.047  2.073 428  0.036  1.609 530  0.041  2.549  958 0.011 0.137 False
                                   trend resid10 z<-2        next20 resid -1.010 -2.317  31 -0.571 -1.483  64 -0.731 -2.468   95 0.014 0.159 False
                             gaps overnight 5d bottom        next10 resid  0.448  3.425 477  0.044  0.358 614  0.222  2.419 1091 0.016 0.167 False
                intraday QQQ/SPY dollar volume 5d top opposite sign >1.5% -0.068 -3.299  98 -0.015 -0.663 138 -0.038 -2.310  236 0.021 0.209 False
                                gaps overnight 5d top        next10 resid -0.217 -1.364 422 -0.206 -1.704 516 -0.213 -2.178  938 0.029 0.274 False
                          intraday am resid 5d bottom opposite sign >1.5% -0.046 -2.230  68 -0.021 -1.013  89 -0.032 -2.141  157 0.032 0.282 False
                                    semis SMH/QQQ z>2        next20 resid -0.312 -0.678  28 -0.655 -1.796  84 -0.590 -2.020  112 0.043 0.325 False
                                          vol VIX top opposite sign >1.5%  0.031  1.885 627  0.016  0.851 472  0.025  2.005 1099 0.045 0.325 False
combo >=2 of VIX top, mom120 top, overnight 5d bottom        next10 resid  0.273  1.304 407  0.422  1.483 355  0.346  1.991  762 0.046 0.325 False
                                   trend resid10 z<-2        next10 resid -0.655 -1.782  31 -0.286 -1.165  64 -0.414 -1.991   95 0.046 0.325 False
             intraday QQQ/SPY dollar volume 5d bottom        next10 resid  0.603  2.331  65  0.168  0.616  63  0.394  1.949  128 0.051 0.342 False
                                     macro TNX bottom opposite sign >1.5% -0.009 -0.617 485 -0.029 -2.544 440 -0.019 -1.905  925 0.057 0.361 False
                          macro credit HYG/IEF bottom opposite sign >1.5% -0.008 -0.323 168 -0.033 -2.715 252 -0.024 -1.865  420 0.062 0.363 False
                                      trend mom20 top      |next10 resid|  0.186  1.527 397  0.111  1.138 552  0.143  1.865  949 0.062 0.363 False
             intraday QQQ/SPY dollar volume 5d bottom        next20 resid  0.528  0.963  65  0.753  1.668  63  0.656  1.815  128 0.069 0.389 False
                             gaps overnight 5d bottom        next20 resid  0.419  1.740 477  0.161  0.804 609  0.271  1.755 1086 0.079 0.421 False
             intraday QQQ/SPY dollar volume 5d bottom      |next10 resid| -0.067 -0.370  65 -0.374 -2.453  63 -0.216 -1.744  128 0.081 0.421 False
                                gaps overnight 5d top      |next10 resid|  0.237  2.487 422 -0.014 -0.187 516  0.100  1.662  938 0.097 0.467 False
                                   semis SMH/QQQ z<-2 opposite sign >1.5%  0.116  1.602  69  0.027  0.604  37  0.086  1.661  106 0.097 0.467 False
                                vol VXN-VIX 5d bottom      |next10 resid|  0.136  1.833 374  0.094  0.906 552  0.111  1.616  926 0.106 0.478 False

Tails for passing signals: q10 / q50 / q90 on | off, mean on, mean on without its top 5%
combo >=2 of VIX top, mom120 top, overnight 5d bottom |next10 resid|         on   0.27   1.45   3.47 | off   0.15   0.85   2.35  mean   1.70  trim   1.50
vol VIX top                    |next10 resid|         on   0.24   1.27   3.34 | off   0.15   0.85   2.30  mean   1.58  trim   1.39
trend mom120 top               |next10 resid|         on   0.21   1.08   3.33 | off   0.15   0.89   2.35  mean   1.47  trim   1.28
gaps overnight 5d bottom       |next10 resid|         on   0.19   1.08   2.68 | off   0.15   0.87   2.45  mean   1.31  trim   1.16

Episodes (20d residual |z| > 2.5 onsets) 2006+: 18, QQQ up 12
combo >=2 of VIX top, mom120 top, overnight 5d bottom onsets  159  precision (episode within 20)  6.3%  episodes pre-flagged 38.9%  base rate of an episode in any 20  6.8%
vol VIX top                    onsets  111  precision (episode within 20)  5.4%  episodes pre-flagged 44.4%  base rate of an episode in any 20  6.8%
trend mom120 top               onsets   80  precision (episode within 20)  3.8%  episodes pre-flagged 33.3%  base rate of an episode in any 20  6.8%
gaps overnight 5d bottom       onsets  369  precision (episode within 20)  7.6%  episodes pre-flagged 72.2%  base rate of an episode in any 20  6.8%

Now (2026-12-22): on = trend mom60 bottom, trend mom120 bottom, trend ratio > sma50, vol VXN-VIX 5d bottom, concen QQQ-QQEW 60d bottom; 10d resid z +1.03, 20d +0.51
```
