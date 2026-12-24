Early detection of divergences: stock vs QQQ, stock vs SPY, QQQ vs SPY (user question 2026-12-22: META up for weeks
while QQQ fell). Four detectors, all known at the close d:
  1. cap-weight vs equal-weight gap: 20d log return QQQ - QQEW (SPY - RSP), z-score vs the past 252 sessions.
  2. correlation break: 20d corr(stock, bench) minus its 252-session median (index level: corr(QQQ, SPY), and the
     member average of each name's break).
  3. residual drift: 10-session sum of beta-adjusted residuals (beta = 252d, lagged one day) over 60d residual vol*sqrt(10).
  4. implied correlation: CBOE COR1M / COR3M low (expanding 20% quantile, prior session: settles after the close), alone and
     with breadth200 falling (5d change < 0), and CBOE DSPX high (2014+).
Universe: point-in-time top-100 (swing_scanner.pit_top, DB candles, delisted names included); QQEW/RSP from Yahoo.
Targets over the next 10 sessions: residual (signed = does the divergence continue; |.| = does one open), the opposite-sign
event (stock and bench move opposite ways, |gap| > 5%), member dispersion of (stock - bench), QQQ - SPY spread.
Stats: on-minus-off by OLS with HAC (maxlags 10) errors; panel signals are averaged per date first. Pass = same sign and
|t| > 2 in both halves (2017..2021 | 2022+) and BH q < 0.10. Episode test: a divergence episode starts when the 20-session
residual z first crosses 3 (no episode in the prior 20 sessions); lead = sessions from the first alarm in the prior 20 to
the start, plus how much residual was still ahead after the alarm.
  cd backend && deck-stack exec backend -- env PYTHONPATH=/app python discrepancy_signals.py
```
tests 132, pass 21; effect = on minus off (resid / dispersion in % points, events as share)
Panel rows: n = dates with at least one name on; residual targets in % (log x100).
                                 signal                              target     h1     t1   n1     h2     t2   n2    all      t    n     p    bh  pass
                            4 DSPX high            next10 dispersion vs SPY  1.114  4.175  477  1.299  6.548  840  1.523  9.265 1317 0.000 0.000  True
                  5 earnings in next 10               |next10 resid| vs QQQ  1.951 11.664 1233  3.572 14.644 1209  2.754 17.537 2442 0.000 0.000  True
                  5 earnings in next 10          opposite-sign event vs QQQ  0.080  7.875 1233  0.106  9.514 1209  0.093 12.251 2442 0.000 0.000  True
                            4 DSPX high          share opposite-sign vs SPY  0.047  7.175  477  0.045  5.495  840  0.058  9.728 1317 0.000 0.000  True
                            4 DSPX high            next10 dispersion vs QQQ  1.114  4.175  477  1.299  6.548  840  1.523  9.265 1317 0.000 0.000  True
                  5 earnings in next 10          opposite-sign event vs SPY  0.109  9.363 1233  0.121 11.352 1209  0.115 14.539 2442 0.000 0.000  True
                  5 earnings in next 10               |next10 resid| vs SPY  2.107 12.578 1233  3.604 14.316 1209  2.848 17.948 2442 0.000 0.000  True
             2 corr(QQQ,SPY) break<-0.1            next10 dispersion vs QQQ -0.490 -2.241  207 -1.358 -4.981   55 -1.117 -6.398  262 0.000 0.000  True
             2 corr(QQQ,SPY) break<-0.1            next10 dispersion vs SPY -0.490 -2.241  207 -1.358 -4.981   55 -1.117 -6.398  262 0.000 0.000  True
            4b realized dispersion high            next10 dispersion vs SPY  0.885  2.859  334  1.119  5.412  495  1.210  6.385  829 0.000 0.000  True
            4b realized dispersion high            next10 dispersion vs QQQ  0.885  2.859  334  1.119  5.412  495  1.210  6.385  829 0.000 0.000  True
                            4 DSPX high          share opposite-sign vs QQQ  0.057  4.913  477  0.036  2.391  840  0.060  6.325 1317 0.000 0.000  True
        5 members reporting next10 high          share opposite-sign vs SPY  0.037  4.435  279  0.051  4.621  288  0.045  5.685  567 0.000 0.000  True
                   3 QQQ/SPY resid z<-2    QQQ-SPY next10 opposite sign >2% -0.043 -4.378   12 -0.025 -3.296   36 -0.034 -5.458   48 0.000 0.000  True
5 top-10 megacaps reporting next10 >= 3          share opposite-sign vs SPY  0.031  3.285  225  0.052  4.841  260  0.045  5.301  485 0.000 0.000  True
        4 DSPX high & realized not high          share opposite-sign vs SPY  0.039  5.247  289  0.012  1.507  424  0.031  5.163  713 0.000 0.000 False
                      2 corr break<-0.3          opposite-sign event vs QQQ  0.027  2.770 1133  0.041  4.223 1132  0.034  4.945 2265 0.000 0.000  True
5 top-10 megacaps reporting next10 >= 3          share opposite-sign vs QQQ  0.047  2.756  225  0.068  3.921  260  0.061  4.670  485 0.000 0.000  True
        5 members reporting next10 high          share opposite-sign vs QQQ  0.046  3.248  279  0.063  3.663  288  0.056  4.650  567 0.000 0.000  True
5 top-10 megacaps reporting next10 >= 3            next10 dispersion vs QQQ  0.443  1.993  225  1.273  4.841  260  0.952  4.377  485 0.000 0.000 False
5 top-10 megacaps reporting next10 >= 3            next10 dispersion vs SPY  0.443  1.993  225  1.273  4.841  260  0.952  4.377  485 0.000 0.000 False
                            4 COR1M low          share opposite-sign vs SPY -0.004 -0.411  309  0.036  4.140  628  0.032  4.211  937 0.000 0.000 False
        5 members reporting next10 high            next10 dispersion vs QQQ  0.478  2.147  279  1.128  4.478  288  0.831  4.065  567 0.000 0.000  True
        5 members reporting next10 high            next10 dispersion vs SPY  0.478  2.147  279  1.128  4.478  288  0.831  4.065  567 0.000 0.000  True
                            4 COR3M low          share opposite-sign vs SPY -0.013 -1.499  317  0.024  2.643  773  0.026  3.487 1090 0.000 0.003 False
            4b realized dispersion high          share opposite-sign vs SPY  0.010  1.358  334  0.021  2.238  495  0.024  3.342  829 0.001 0.004 False
                            4 COR1M low          share opposite-sign vs QQQ -0.006 -0.492  309  0.045  3.177  628  0.037  3.329  937 0.001 0.004 False
                      2 corr break<-0.3          opposite-sign event vs SPY  0.019  2.169 1142  0.022  2.358 1136  0.020  3.203 2278 0.001 0.006  True
        4 DSPX high & realized not high          share opposite-sign vs QQQ  0.036  2.892  289  0.009  0.680  424  0.029  2.948  713 0.003 0.015 False
             2 corr(QQQ,SPY) break<-0.1          share opposite-sign vs SPY -0.005 -0.453  207 -0.027 -2.404   55 -0.026 -2.938  262 0.003 0.015 False
        3 resid z>2 (stock up vs bench)          opposite-sign event vs QQQ -0.028 -2.403  930 -0.024 -1.748  946 -0.026 -2.884 1876 0.004 0.017 False
            4b realized dispersion high              |QQQ-SPY next10 resid|  0.006  3.037  334  0.001  0.733  495  0.003  2.820  829 0.005 0.020 False
                            4 COR3M low              |QQQ-SPY next10 resid| -0.003 -2.061  317 -0.002 -1.772  773 -0.003 -2.794 1090 0.005 0.021 False
            4b realized dispersion high          share opposite-sign vs QQQ  0.025  1.730  334  0.018  1.236  495  0.029  2.737  829 0.006 0.024 False
       4 COR3M low & breadth200 falling          share opposite-sign vs SPY -0.026 -3.561  106  0.014  1.667  336  0.019  2.424  442 0.015 0.058 False
                            4 DSPX high              |QQQ-SPY next10 resid|  0.005  3.257  477  0.000  0.009  840  0.002  2.312 1317 0.021 0.076 False
                            4 COR3M low          share opposite-sign vs QQQ -0.023 -1.794  317  0.026  1.719  773  0.024  2.259 1090 0.024 0.085 False
                            4 COR1M low QQQ-SPY next10 resid (signed, up=+) -0.001 -0.636  309 -0.004 -1.700  628 -0.003 -2.097  937 0.036 0.125 False
             2 corr(QQQ,SPY) break<-0.1              |QQQ-SPY next10 resid| -0.003 -1.754  207 -0.004 -3.966   55 -0.003 -2.085  262 0.037 0.125 False
                            4 COR1M low              |QQQ-SPY next10 resid| -0.003 -2.183  309 -0.001 -0.515  628 -0.002 -1.977  937 0.048 0.159 False
                    3 QQQ/SPY resid z>2    QQQ-SPY next10 opposite sign >2% -0.024 -1.117   52 -0.025 -3.306   40 -0.023 -1.906   92 0.057 0.182 False
                            4 COR3M low QQQ-SPY next10 resid (signed, up=+) -0.002 -0.756  317 -0.003 -1.051  773 -0.003 -1.824 1090 0.068 0.208 False
                    1 QQQ-QQEW gap z<-2            next10 dispersion vs QQQ  0.528  0.729   35  0.971  1.740   50  0.924  1.816   85 0.069 0.208 False
                    1 QQQ-QQEW gap z<-2            next10 dispersion vs SPY  0.528  0.729   35  0.971  1.740   50  0.924  1.816   85 0.069 0.208 False
        4 DSPX high & realized not high    QQQ-SPY next10 opposite sign >2% -0.010 -0.499  289 -0.023 -1.970  424 -0.019 -1.803  713 0.071 0.209 False
                        4c VXN/VIX high QQQ-SPY next10 resid (signed, up=+) -0.001 -0.468  273 -0.005 -1.980  307 -0.003 -1.786  580 0.074 0.209 False
                      1 SPY-RSP gap z>2              |QQQ-SPY next10 resid|  0.010  1.906   30  0.002  0.926   54  0.005  1.783   84 0.075 0.209 False
     3 resid z<-2 (stock down vs bench)       next10 resid continues vs SPY  0.432  1.790 1009  0.258  0.799  986  0.346  1.725 1995 0.085 0.233 False
           2 member avg corr break<-0.1            next10 dispersion vs QQQ -0.553 -2.567  452 -0.124 -0.492  453 -0.326 -1.704  905 0.088 0.238 False
                     1 SPY-RSP gap z<-2 QQQ-SPY next10 resid (signed, up=+)  0.012  1.899   37  0.002  0.472   43  0.006  1.668   80 0.095 0.245 False
       4 COR3M low & breadth200 falling          share opposite-sign vs QQQ -0.037 -2.859  106  0.016  1.233  336  0.018  1.640  442 0.101 0.245 False
        4 DSPX high & realized not high            next10 dispersion vs SPY  0.359  1.252  289 -0.121 -0.638  424  0.291  1.639  713 0.101 0.245 False
        4 DSPX high & realized not high            next10 dispersion vs QQQ  0.359  1.252  289 -0.121 -0.638  424  0.291  1.639  713 0.101 0.245 False
                            4 DSPX high QQQ-SPY next10 resid (signed, up=+)  0.001  0.322  477 -0.004 -1.973  840 -0.002 -1.634 1317 0.102 0.245 False
            4b realized dispersion high    QQQ-SPY next10 opposite sign >2%  0.041  1.638  334  0.013  0.882  495  0.022  1.634  829 0.102 0.245 False
             2 corr(QQQ,SPY) break<-0.1          share opposite-sign vs QQQ  0.001  0.070  207 -0.028 -1.131   55 -0.023 -1.561  262 0.119 0.279 False
                    3 QQQ/SPY resid z>2      QQQ-SPY next10 resid continues  0.014  1.634   52  0.001  0.364   40  0.009  1.528   92 0.126 0.293 False
                      2 corr break<-0.3               |next10 resid| vs SPY  0.002  0.019 1142 -0.279 -1.901 1136 -0.138 -1.512 2278 0.130 0.297 False
       4 COR3M low & breadth200 falling              |QQQ-SPY next10 resid| -0.002 -1.478  106 -0.000 -0.444  336 -0.001 -1.454  442 0.146 0.327 False
                        4c VXN/VIX high          share opposite-sign vs QQQ  0.001  0.089  273  0.029  1.593  307  0.018  1.432  580 0.152 0.335 False
           2 member avg corr break<-0.1            next10 dispersion vs SPY -0.498 -2.291  408 -0.161 -0.639  442 -0.271 -1.394  850 0.163 0.353 False
           2 member avg corr break<-0.1          share opposite-sign vs QQQ -0.007 -0.567  452  0.037  2.417  453  0.015  1.380  905 0.167 0.357 False
                     1 SPY-RSP gap z<-2    QQQ-SPY next10 opposite sign >2%  0.179  1.606   37 -0.001 -0.052   43  0.082  1.360   80 0.174 0.359 False
                        4c VXN/VIX high          share opposite-sign vs SPY  0.000  0.055  273  0.019  1.499  307  0.013  1.360  580 0.174 0.359 False
                   3 QQQ/SPY resid z<-2      QQQ-SPY next10 resid continues  0.000  0.154   12  0.004  1.201   36  0.004  1.336   48 0.181 0.368 False
     3 resid z<-2 (stock down vs bench)               |next10 resid| vs QQQ  0.219  1.068  944  0.188  0.809  943  0.204  1.313 1887 0.189 0.378 False
            4b realized dispersion high QQQ-SPY next10 resid (signed, up=+)  0.002  0.524  334 -0.005 -2.554  495 -0.002 -1.306  829 0.192 0.378 False
             2 corr(QQQ,SPY) break<-0.1 QQQ-SPY next10 resid (signed, up=+)  0.001  0.552  207  0.002  0.993   55  0.002  1.257  262 0.209 0.405 False
                    1 QQQ-QQEW gap z<-2 QQQ-SPY next10 resid (signed, up=+)  0.011  1.756   35  0.000  0.076   50  0.004  1.221   85 0.222 0.425 False
             2 corr(QQQ,SPY) break<-0.1    QQQ-SPY next10 opposite sign >2% -0.021 -1.199  207 -0.026 -3.306   55 -0.016 -1.174  262 0.240 0.453 False
           2 member avg corr break<-0.1          share opposite-sign vs SPY  0.002  0.226  408  0.011  1.065  442  0.008  1.162  850 0.245 0.456 False
        3 resid z>2 (stock up vs bench)               |next10 resid| vs QQQ -0.165 -0.658  930 -0.187 -0.998  946 -0.176 -1.128 1876 0.259 0.469 False
                    3 QQQ/SPY resid z>2              |QQQ-SPY next10 resid|  0.010  1.274   52 -0.001 -0.373   40  0.005  1.120   92 0.263 0.469 False
                      2 corr break<-0.3       next10 resid continues vs SPY -0.176 -0.992 1108 -0.075 -0.552 1136 -0.125 -1.120 2244 0.263 0.469 False
                    1 QQQ-QQEW gap z<-2    QQQ-SPY next10 opposite sign >2%  0.133  1.281   35 -0.005 -0.257   50  0.051  1.067   85 0.286 0.493 False
        3 resid z>2 (stock up vs bench)          opposite-sign event vs SPY -0.009 -0.764  965 -0.010 -0.737  966 -0.009 -1.057 1931 0.291 0.493 False
        4 DSPX high & realized not high QQQ-SPY next10 resid (signed, up=+) -0.002 -0.860  289 -0.000 -0.276  424 -0.001 -1.055  713 0.292 0.493 False
     3 resid z<-2 (stock down vs bench)          opposite-sign event vs QQQ -0.001 -0.070  944  0.022  1.438  943  0.010  1.052 1887 0.293 0.493 False
                    1 QQQ-QQEW gap z<-2          share opposite-sign vs SPY  0.022  1.878   35  0.007  0.257   50  0.018  1.043   85 0.297 0.493 False
5 top-10 megacaps reporting next10 >= 3              |QQQ-SPY next10 resid|  0.000  0.165  225  0.002  1.363  260  0.001  1.039  485 0.299 0.493 False
                            4 COR3M low    QQQ-SPY next10 opposite sign >2%  0.015  0.572  317 -0.024 -1.407  773 -0.012 -0.978 1090 0.328 0.522 False
                      1 SPY-RSP gap z>2            next10 dispersion vs SPY  2.219  3.112   30 -0.745 -1.162   54  0.545  0.977   84 0.329 0.522 False
                      1 SPY-RSP gap z>2            next10 dispersion vs QQQ  2.219  3.112   30 -0.745 -1.162   54  0.545  0.977   84 0.329 0.522 False
                   3 QQQ/SPY resid z<-2              |QQQ-SPY next10 resid| -0.004 -2.019   12 -0.001 -0.240   36 -0.002 -0.962   48 0.336 0.522 False
                     1 QQQ-QQEW gap z>2          share opposite-sign vs SPY -0.007 -0.474   50  0.027  1.087   70  0.017  0.961  120 0.336 0.522 False
        4 DSPX high & realized not high              |QQQ-SPY next10 resid| -0.000 -0.332  289 -0.001 -0.787  424 -0.001 -0.947  713 0.344 0.525 False
                    1 QQQ-QQEW gap z<-2          share opposite-sign vs QQQ  0.080  1.709   35 -0.022 -0.709   50  0.025  0.942   85 0.346 0.525 False
                     1 QQQ-QQEW gap z>2              |QQQ-SPY next10 resid|  0.001  0.514   50  0.002  0.862   70  0.002  0.927  120 0.354 0.531 False
                  5 earnings in next 10       next10 resid continues vs QQQ -0.211 -1.011 1199 -0.082 -0.342 1209 -0.146 -0.917 2408 0.359 0.532 False
     3 resid z<-2 (stock down vs bench)               |next10 resid| vs SPY  0.099  0.547 1009  0.167  0.707  986  0.133  0.896 1995 0.370 0.543 False
                      1 SPY-RSP gap z>2          share opposite-sign vs SPY -0.003 -0.239   30  0.015  0.563   54  0.017  0.814   84 0.416 0.603 False
                            4 COR1M low            next10 dispersion vs QQQ -0.676 -3.206  309  0.059  0.243  628  0.162  0.780  937 0.436 0.618 False
                            4 COR1M low            next10 dispersion vs SPY -0.676 -3.206  309  0.059  0.243  628  0.162  0.780  937 0.436 0.618 False
       4 COR3M low & breadth200 falling            next10 dispersion vs SPY -0.822 -3.376  106 -0.128 -0.610  336  0.153  0.754  442 0.451 0.626 False
       4 COR3M low & breadth200 falling            next10 dispersion vs QQQ -0.822 -3.376  106 -0.128 -0.610  336  0.153  0.754  442 0.451 0.626 False
     3 resid z<-2 (stock down vs bench)       next10 resid continues vs QQQ  0.318  1.185  944 -0.028 -0.093  943  0.145  0.713 1887 0.476 0.655 False
                     1 QQQ-QQEW gap z>2 QQQ-SPY next10 resid (signed, up=+) -0.006 -1.340   50  0.001  0.214   70 -0.002 -0.675  120 0.500 0.680 False
        5 members reporting next10 high              |QQQ-SPY next10 resid| -0.000 -0.326  279  0.002  1.244  288  0.001  0.648  567 0.517 0.696 False
        5 members reporting next10 high QQQ-SPY next10 resid (signed, up=+)  0.001  0.467  279 -0.003 -1.260  288 -0.001 -0.633  567 0.527 0.701 False
5 top-10 megacaps reporting next10 >= 3 QQQ-SPY next10 resid (signed, up=+)  0.002  0.624  225 -0.003 -1.312  260 -0.001 -0.626  485 0.532 0.701 False
                     1 QQQ-QQEW gap z>2    QQQ-SPY next10 opposite sign >2% -0.002 -0.082   50 -0.011 -0.697   70 -0.009 -0.608  120 0.543 0.701 False
                        4c VXN/VIX high              |QQQ-SPY next10 resid|  0.000  0.091  273  0.001  0.828  307  0.001  0.605  580 0.545 0.701 False
                        4c VXN/VIX high    QQQ-SPY next10 opposite sign >2%  0.002  0.114  273  0.015  0.849  307  0.008  0.599  580 0.549 0.701 False
                     1 SPY-RSP gap z<-2            next10 dispersion vs SPY  0.396  0.555   37 -0.015 -0.037   43  0.239  0.573   80 0.566 0.701 False
                     1 SPY-RSP gap z<-2            next10 dispersion vs QQQ  0.396  0.555   37 -0.015 -0.037   43  0.239  0.573   80 0.566 0.701 False
                     1 SPY-RSP gap z<-2          share opposite-sign vs SPY  0.017  1.269   37 -0.007 -0.377   43  0.007  0.572   80 0.567 0.701 False
                     1 SPY-RSP gap z<-2              |QQQ-SPY next10 resid|  0.005  0.944   37 -0.001 -0.460   43  0.002  0.571   80 0.568 0.701 False
                     1 SPY-RSP gap z<-2          share opposite-sign vs QQQ  0.079  1.655   37 -0.046 -2.524   43  0.015  0.559   80 0.576 0.704 False
                  5 earnings in next 10       next10 resid continues vs SPY -0.029 -0.134 1199 -0.147 -0.609 1209 -0.088 -0.542 2408 0.588 0.711 False
       4 COR3M low & breadth200 falling QQQ-SPY next10 resid (signed, up=+)  0.002  0.986  106 -0.001 -0.426  336 -0.001 -0.535  442 0.593 0.711 False
                      2 corr break<-0.3               |next10 resid| vs QQQ  0.370  1.225 1133 -0.195 -1.388 1132  0.088  0.521 2265 0.603 0.717 False
        3 resid z>2 (stock up vs bench)       next10 resid continues vs SPY  0.182  0.492  965 -0.386 -1.176  966 -0.102 -0.411 1931 0.681 0.803 False
       4 COR3M low & breadth200 falling    QQQ-SPY next10 opposite sign >2% -0.015 -0.965  106  0.007  0.478  336 -0.005 -0.393  442 0.695 0.811 False
                     1 QQQ-QQEW gap z>2          share opposite-sign vs QQQ -0.021 -1.087   50  0.022  0.604   70  0.009  0.375  120 0.708 0.820 False
     3 resid z<-2 (stock down vs bench)          opposite-sign event vs SPY -0.004 -0.413 1009  0.011  0.759  986  0.003  0.350 1995 0.726 0.834 False
                            4 COR1M low    QQQ-SPY next10 opposite sign >2%  0.021  0.906  309 -0.014 -0.955  628 -0.004 -0.331  937 0.741 0.843 False
5 top-10 megacaps reporting next10 >= 3    QQQ-SPY next10 opposite sign >2%  0.019  0.747  225 -0.007 -0.386  260  0.005  0.310  485 0.757 0.844 False
                            4 DSPX high    QQQ-SPY next10 opposite sign >2%  0.027  1.451  477 -0.009 -0.550  840  0.003  0.295 1317 0.768 0.844 False
                    1 QQQ-QQEW gap z<-2              |QQQ-SPY next10 resid|  0.005  1.011   35 -0.002 -1.257   50  0.001  0.281   85 0.778 0.844 False
                        4c VXN/VIX high            next10 dispersion vs SPY -0.597 -2.950  273  0.305  0.999  307 -0.064 -0.278  580 0.781 0.844 False
                        4c VXN/VIX high            next10 dispersion vs QQQ -0.597 -2.950  273  0.305  0.999  307 -0.064 -0.278  580 0.781 0.844 False
        3 resid z>2 (stock up vs bench)       next10 resid continues vs QQQ  0.157  0.433  930 -0.276 -0.936  946 -0.062 -0.264 1876 0.792 0.844 False
                     1 QQQ-QQEW gap z>2            next10 dispersion vs SPY  0.290  0.418   50 -0.631 -1.196   70 -0.111 -0.259  120 0.795 0.844 False
                     1 QQQ-QQEW gap z>2            next10 dispersion vs QQQ  0.290  0.418   50 -0.631 -1.196   70 -0.111 -0.259  120 0.795 0.844 False
                      2 corr break<-0.3       next10 resid continues vs QQQ -0.228 -1.064 1099  0.157  1.111 1132 -0.033 -0.254 2231 0.800 0.844 False
        3 resid z>2 (stock up vs bench)               |next10 resid| vs SPY  0.233  0.812  965 -0.162 -0.689  966  0.036  0.192 1931 0.848 0.883 False
        5 members reporting next10 high    QQQ-SPY next10 opposite sign >2%  0.015  0.664  279 -0.009 -0.577  288  0.003  0.181  567 0.857 0.883 False
                            4 COR3M low            next10 dispersion vs QQQ -0.856 -3.969  317 -0.525 -2.101  773 -0.036 -0.173 1090 0.863 0.883 False
                            4 COR3M low            next10 dispersion vs SPY -0.856 -3.969  317 -0.525 -2.101  773 -0.036 -0.173 1090 0.863 0.883 False
                      1 SPY-RSP gap z>2 QQQ-SPY next10 resid (signed, up=+)  0.006  0.772   30 -0.002 -0.433   54  0.001  0.127   84 0.899 0.913 False
                      1 SPY-RSP gap z>2    QQQ-SPY next10 opposite sign >2% -0.009 -0.265   30  0.013  0.365   54  0.002  0.094   84 0.925 0.932 False
                      1 SPY-RSP gap z>2          share opposite-sign vs QQQ -0.035 -2.034   30  0.009  0.201   54  0.001  0.039   84 0.969 0.969 False

Tails for passing signals: q10 / q50 / q90 on | off, mean on, mean on without its top 5%
4 DSPX high                            next10 dispersion vs SPY               on    4.72    6.45    9.39 | off    3.86    5.06    7.16  mean   6.87  trim   6.55
5 earnings in next 10                  |next10 resid| vs QQQ                  on    0.82    4.58   13.13 | off    0.49    2.78    8.65  mean   6.18  trim   5.19
5 earnings in next 10                  opposite-sign event vs QQQ             on    0.00    0.00    1.00 | off    0.00    0.00    1.00  mean   0.27  trim   0.00
4 DSPX high                            share opposite-sign vs SPY             on    0.07    0.16    0.27 | off    0.04    0.10    0.19  mean   0.17  trim   0.16
4 DSPX high                            next10 dispersion vs QQQ               on    4.72    6.45    9.39 | off    3.86    5.06    7.16  mean   6.87  trim   6.55
5 earnings in next 10                  opposite-sign event vs SPY             on    0.00    0.00    1.00 | off    0.00    0.00    1.00  mean   0.23  trim   0.00
5 earnings in next 10                  |next10 resid| vs SPY                  on    0.81    4.50   13.11 | off    0.48    2.71    8.45  mean   6.14  trim   5.13
2 corr(QQQ,SPY) break<-0.1             next10 dispersion vs QQQ               on    3.93    5.02    6.71 | off    4.16    5.88    8.78  mean   5.15  trim   5.01
2 corr(QQQ,SPY) break<-0.1             next10 dispersion vs SPY               on    3.93    5.02    6.71 | off    4.16    5.88    8.78  mean   5.15  trim   5.01
4b realized dispersion high            next10 dispersion vs SPY               on    4.65    6.51    9.66 | off    3.98    5.40    7.80  mean   6.96  trim   6.64
4b realized dispersion high            next10 dispersion vs QQQ               on    4.65    6.51    9.66 | off    3.98    5.40    7.80  mean   6.96  trim   6.64
4 DSPX high                            share opposite-sign vs QQQ             on    0.08    0.19    0.37 | off    0.05    0.13    0.30  mean   0.21  trim   0.19
5 members reporting next10 high        share opposite-sign vs SPY             on    0.08    0.16    0.28 | off    0.05    0.11    0.22  mean   0.17  trim   0.16
3 QQQ/SPY resid z<-2                   QQQ-SPY next10 opposite sign >2%       on    0.00    0.00    0.00 | off    0.00    0.00    0.00  mean   0.00  trim    nan
5 top-10 megacaps reporting next10 >= 3 share opposite-sign vs SPY             on    0.08    0.17    0.28 | off    0.05    0.12    0.22  mean   0.17  trim   0.16
2 corr break<-0.3                      opposite-sign event vs QQQ             on    0.00    0.00    1.00 | off    0.00    0.00    1.00  mean   0.21  trim   0.00
5 top-10 megacaps reporting next10 >= 3 share opposite-sign vs QQQ             on    0.09    0.21    0.41 | off    0.05    0.14    0.32  mean   0.23  trim   0.22
5 members reporting next10 high        share opposite-sign vs QQQ             on    0.10    0.20    0.40 | off    0.05    0.14    0.32  mean   0.23  trim   0.21
5 members reporting next10 high        next10 dispersion vs QQQ               on    4.78    6.34    9.41 | off    3.99    5.55    8.38  mean   6.79  trim   6.52
5 members reporting next10 high        next10 dispersion vs SPY               on    4.78    6.34    9.41 | off    3.99    5.55    8.38  mean   6.79  trim   6.52
2 corr break<-0.3                      opposite-sign event vs SPY             on    0.00    0.00    1.00 | off    0.00    0.00    1.00  mean   0.15  trim   0.00

Episodes: 20-session residual |z| first crosses 3 (none in the prior 20). Lead = sessions from the first alarm in the
prior 20 sessions; ahead = signed residual (episode direction) from the alarm close to the episode start, % median;
precision = share of alarms followed by an episode within 20 sessions, same direction.
QQQ vs SPY     3 resid z>2          episodes     5  pre-flagged 100.0%  median lead  9.0  residual ahead (next10 from alarm, lead<=10) median  2.75 q25  2.13  alarms 43  precision 14.0%
QQQ vs SPY     2 corr break<-0.1    episodes     5  pre-flagged  0.0%  median lead  nan  residual ahead (next10 from alarm, lead<=10) median   nan q25   nan  alarms 39  precision  0.0%
stock vs QQQ   3 resid |z|>2        episodes   235  pre-flagged 99.1%  median lead 10.0  residual ahead (next10 from alarm, lead<=10) median  7.54 q25  4.48  alarms 4610  precision  7.9%
stock vs QQQ   2 corr break<-0.3    episodes   235  pre-flagged 29.8%  median lead 16.0  residual ahead (next10 from alarm, lead<=10) median  5.69 q25  0.52  alarms 5125  precision  1.7%
stock vs QQQ   5 earnings next10    episodes   235  pre-flagged 62.1%  median lead 16.0  residual ahead (next10 from alarm, lead<=10) median  7.90 q25  2.71  alarms 6915  precision  1.4%
stock vs SPY   3 resid |z|>2        episodes   231  pre-flagged 98.7%  median lead 10.0  residual ahead (next10 from alarm, lead<=10) median  7.28 q25  4.78  alarms 4670  precision  7.7%
stock vs SPY   2 corr break<-0.3    episodes   231  pre-flagged 31.2%  median lead 15.5  residual ahead (next10 from alarm, lead<=10) median  3.62 q25  2.43  alarms 4954  precision  1.8%
stock vs SPY   5 earnings next10    episodes   231  pre-flagged 62.8%  median lead 15.0  residual ahead (next10 from alarm, lead<=10) median  6.41 q25  4.14  alarms 6915  precision  1.5%
Earnings coverage (share of members with a Yahoo date that year): 2017 93%, 2018 95%, 2019 94%, 2020 94%, 2021 97%, 2022 95%, 2023 99%, 2024 100%, 2025 100%, 2026 100%
stock vs QQQ: episodes with an earnings reaction inside their 20-session window: 49% (base rate of such a window: 31%)
stock vs SPY: episodes with an earnings reaction inside their 20-session window: 47% (base rate of such a window: 31%)

Now (2026-12-11): QQQ-QQEW gap z -0.98, SPY-RSP gap z -0.84, QQQ/SPY resid z 1.67, corr(QQQ,SPY) break 0.04, COR3M 21.6 (pctile 30%), breadth200 40 (5d -2)
vs QQQ: resid |z|>2: CRM -2.4, MU +2.0, CSCO +3.2; corr break<-0.3: ; META z +1.25 break +0.25
vs SPY: resid |z|>2: CRM -2.3, GE +2.0, MU +2.1, CSCO +3.4; corr break<-0.3: ; META z +1.63 break +0.25

Live (2026-12-21, Yahoo): QQQ/SPY resid z +1.47; VXN/VIX 1.30; DSPX 38.4 (pctile 96%); reporting within 14 days: none
vs QQQ: resid |z|>2 or corr break<-0.3: PFE z-2.0 brk-0.16, CSCO z+2.0 brk+0.21, AVGO z+2.3 brk-0.07; META z +0.93 brk +0.16 20d z +1.71
vs SPY: resid |z|>2 or corr break<-0.3: PFE z-2.1 brk-0.13, CRM z-2.0 brk+0.26, CSCO z+2.2 brk+0.16, AVGO z+2.4 brk-0.14; META z +1.20 brk +0.13 20d z +1.74
```
