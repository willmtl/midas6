# ttt_20_expected_move

Item 20, expected move exhaustion (QQQ, SPY replication). Freeze the implied 1-SD move at the first session of each week:
em = ATM IV (mean of call and put BS IV at the strike nearest spot, 16:15 EOD) * sqrt(T) to that week's last listed expiry
(the Friday weekly). Early approach = the daily high/low touches S0*(1 +- k*em) on session 2 or 3 of the week (k 0.75, 1.0).
From the touch session's close to the expiry close, measure: continuation (signed return in the touch direction, in em units),
realized vol of the remaining sessions / frozen IV (expansion or contraction), finishing beyond the frozen boundary on the touch
side minus the probability the frozen IV gives it from the touch close (exhaustion = negative), and the
next week's ATM IV / frozen IV. Touch weeks vs non-touch weeks (same sessions) by Welch t; continuation vs 0. Down touches are the
wheel's case (0.20-delta 7-DTE put: is the early drop a reason to stand aside or to sell richer premium?).
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_20_expected_move.py
shortcut: touch uses the daily high/low (intraday path), reference price is that session's close, so the touch-day overshoot is
  excluded from the continuation measure; weeks are the observations (QQQ and SPY are the same market, SPY is a replication).

Weeks with a frozen weekly-expiry implied move: QQQ 363, SPY 363 (2020-01-06..2026-12-14). Median frozen em: QQQ 2.39%.

QQQ k0.75: weeks 363, touch down 99, up 82; no-touch weeks RV rest/IV0 median 0.78, finish beyond 1 em 19% (touch weeks 45%)
QQQ k1.0: weeks 363, touch down 57, up 42; no-touch weeks RV rest/IV0 median 0.76, finish beyond 1 em 22% (touch weeks 59%)
SPY k0.75: weeks 363, touch down 93, up 83; no-touch weeks RV rest/IV0 median 0.75, finish beyond 1 em 20% (touch weeks 43%)
SPY k1.0: weeks 363, touch down 53, up 42; no-touch weeks RV rest/IV0 median 0.72, finish beyond 1 em 24% (touch weeks 52%)

## Tests (continuation vs 0; others touch-week minus no-touch-week, Welch t; BH across all rows)

```
                                                        test      m_is     t_is    m_oos   t_oos    m_all  t_all  n_all         q  pass
                      QQQ k0.75 down continuation (em units)  -0.05781  -0.4935  -0.2043  -1.674   -0.117 -1.371     99    0.2182 False
QQQ k0.75 down same-side finish beyond 1 em - frozen-IV prob -0.005075 -0.08513   -0.109  -1.705 -0.04707 -1.069     99    0.3144 False
              QQQ k0.75 down RV rest / IV0: touch - no touch    0.1105    1.647 -0.03545 -0.3784  0.04687 0.8422     99    0.4263 False
     QQQ k0.75 down next-week IV / IV0 - 1: touch - no touch    0.2086    3.886  0.08731   1.628   0.1583  4.073     99 0.0007425 False
                        QQQ k0.75 up continuation (em units)  0.005629  0.04842   0.2166   2.211   0.0931  1.169     82    0.2781 False
  QQQ k0.75 up same-side finish beyond 1 em - frozen-IV prob    0.1279    1.967   0.1155   1.418   0.1228  2.427     82   0.04054 False
                QQQ k0.75 up RV rest / IV0: touch - no touch   -0.0751  -0.9695   -0.328  -4.037  -0.1834 -3.196     82  0.006368 False
       QQQ k0.75 up next-week IV / IV0 - 1: touch - no touch  -0.01065  -0.2188  -0.1244  -2.185 -0.05875  -1.58     82    0.1588 False
                       QQQ k1.0 down continuation (em units)  -0.05062  -0.3252  -0.2354  -1.435  -0.1317 -1.167     57    0.2781 False
 QQQ k1.0 down same-side finish beyond 1 em - frozen-IV prob  -0.06621  -0.9134  -0.1224  -1.454 -0.09086 -1.665     57    0.1396 False
               QQQ k1.0 down RV rest / IV0: touch - no touch   0.04296   0.4522  0.01902  0.1771  0.03345 0.4742     57    0.6558 False
      QQQ k1.0 down next-week IV / IV0 - 1: touch - no touch    0.2259    3.202   0.1176   1.871   0.1782  3.673     57  0.001916 False
                         QQQ k1.0 up continuation (em units)    0.0711    0.482   0.3099   3.125   0.1791  1.921     42    0.0875 False
   QQQ k1.0 up same-side finish beyond 1 em - frozen-IV prob    0.3011    3.934   0.1865    1.92   0.2493  4.112     42 0.0007425 False
                 QQQ k1.0 up RV rest / IV0: touch - no touch   -0.1305   -1.263  -0.2877  -3.095  -0.1999 -2.854     42   0.01535 False
        QQQ k1.0 up next-week IV / IV0 - 1: touch - no touch  -0.07456   -1.052  -0.1016  -1.403 -0.08713 -1.732     42    0.1269 False
                      SPY k0.75 down continuation (em units) -0.004674 -0.04276  -0.3648  -3.785  -0.1557 -2.019     93   0.07331 False
SPY k0.75 down same-side finish beyond 1 em - frozen-IV prob  -0.01946  -0.3442  -0.1961  -3.816 -0.09353 -2.332     93   0.04723 False
              SPY k0.75 down RV rest / IV0: touch - no touch    0.1355     1.85 -0.01307 -0.1492  0.07198  1.278     93    0.2475 False
     SPY k0.75 down next-week IV / IV0 - 1: touch - no touch    0.2581    3.784  0.01515  0.2511   0.1554   3.24     93  0.006368 False
                        SPY k0.75 up continuation (em units)   0.06199   0.5366   0.1782   1.891   0.1096  1.401     83    0.2148 False
  SPY k0.75 up same-side finish beyond 1 em - frozen-IV prob    0.1431    2.055   0.0859    1.11   0.1197  2.314     83   0.04723 False
                SPY k0.75 up RV rest / IV0: touch - no touch   -0.1395   -1.867   -0.313  -3.296  -0.2124 -3.598     83  0.002053 False
       SPY k0.75 up next-week IV / IV0 - 1: touch - no touch  -0.07254   -1.335  -0.1909  -3.001  -0.1223 -2.954     83   0.01253 False
                       SPY k1.0 down continuation (em units)  -0.09561  -0.7083  -0.3467  -2.566  -0.2046  -2.11     53   0.06201 False
 SPY k1.0 down same-side finish beyond 1 em - frozen-IV prob  -0.06042  -0.7673  -0.2063  -2.421  -0.1237 -2.125     53   0.06201 False
               SPY k1.0 down RV rest / IV0: touch - no touch     0.182    2.045    0.101   0.947    0.147  2.161     53    0.0614 False
      SPY k1.0 down next-week IV / IV0 - 1: touch - no touch    0.2802    3.502   0.1203   1.748   0.2107  3.822     53  0.001414 False
                         SPY k1.0 up continuation (em units)  -0.01025 -0.06923  0.05562  0.3689  0.01641 0.1547     42    0.8771 False
   SPY k1.0 up same-side finish beyond 1 em - frozen-IV prob    0.1722    1.941   0.1414   1.426   0.1598  2.436     42   0.04054 False
                 SPY k1.0 up RV rest / IV0: touch - no touch   -0.1798   -1.762  -0.2036  -1.398  -0.1898 -2.268     42    0.0498 False
        SPY k1.0 up next-week IV / IV0 - 1: touch - no touch   -0.1173   -1.547  -0.1868  -2.692  -0.1451 -2.737     42   0.01986 False
```

## Tails: QQQ down-touch (k 0.75) continuation, em units (positive = kept falling)

```
        n    q10    q50    q90     win   mean  mean_ex_top5  top5_share
IS   59.0 -1.071 -0.050  0.983  45.763 -0.058        -0.130    -117.556
OOS  40.0 -1.036 -0.236  0.806  40.000 -0.204        -0.294     -36.730
all  99.0 -1.071 -0.098  0.942  43.434 -0.117        -0.196     -60.527
```

**Verdict:** no test passes (same sign, |t|>2 both halves, q<0.10).

