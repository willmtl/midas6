# ttt_19_surface_dislocation

Item 19, volatility surface dislocation on the 16:15 EOD QQQ/SPY chains (the closing NBBO of every contract is one
synchronized snapshot). Per (session, expiry 2-45 DTE, OTM side), contracts with equally spaced neighbours K-h, K+h:
residual = IV(K) - mean(IV(K-h), IV(K+h)) (strike-convexity outlier). Rich = residual >= +thr, cheap = <= -thr (thr 2, 4 vol pts).
Trade the outlier against its wings for one session: rich -> sell 1 K at the bid, buy 1/2 of each wing at the ask, close next
session buying K at the ask and selling the wings at the bid; cheap -> the mirror. P&L per trade in $ per share, fees 0.65 per
contract (2 contracts-equivalent per leg pair, 4 round trip), also mid-to-mid (no spread) to separate normalization from cost.
Plus the hard check: executable butterfly arbitrage 2*bid(K) > ask(K-h) + ask(K+h) + fees. Normalization = next-session
residual / today's. Session-clustered t, IS 2020-23 / OOS 2024+, BH across the item.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_19_surface_dislocation.py
shortcut: strike neighbours on the same expiry only (expiry neighbours have different T and events); one session holding,
  no delta hedge (the 1 : -1/2 : -1/2 fly is near delta-neutral for equal spacing); 16:15 quotes are wider than intraday ones,
  so executable results are conservative, but synchronized intraday quotes would be needed for an intraday version.

QQQ: 1766184 contract-sessions with equal-spaced neighbours, residual |res| median 0.02 vol pts, p99 1.0; executable fly arbitrage after fees: 6 (0.000%), median credit $0.004/sh on 1 sessions; next-session arb persists 0%
QQQ rich thr 2 vol pts: n 2010 on 185 sessions, median next-session residual / today -0.00 (share fully reverted, ratio < 0.5: 95%), median half-spread of K $0.710 vs median mid P&L $0.495
QQQ cheap thr 2 vol pts: n 2261 on 187 sessions, median next-session residual / today 0.00 (share fully reverted, ratio < 0.5: 93%), median half-spread of K $0.145 vs median mid P&L $0.397
QQQ rich thr 4 vol pts: n 733 on 78 sessions, median next-session residual / today -0.00 (share fully reverted, ratio < 0.5: 94%), median half-spread of K $0.765 vs median mid P&L $0.575
QQQ cheap thr 4 vol pts: n 734 on 74 sessions, median next-session residual / today 0.00 (share fully reverted, ratio < 0.5: 93%), median half-spread of K $0.110 vs median mid P&L $0.508

QQQ rich >= 2 vp, mid P&L $/sh tails:
```
          n   q10    q50    q90     win   mean  mean_ex_top5  top5_share
IS    249.0  0.01  0.297  0.855  98.394  0.389         0.343      16.050
OOS  1761.0  0.08  0.517  1.158  97.956  0.577         0.517      14.958
all  2010.0  0.06  0.495  1.138  98.010  0.554         0.494      15.254
```
executable:
```
          n    q10    q50    q90    win   mean  mean_ex_top5  top5_share
IS    249.0 -3.489 -0.971 -0.051  0.000 -1.350        -1.417       0.131
OOS  1761.0 -2.656 -0.686 -0.111  0.057 -1.086        -1.140       0.273
all  2010.0 -2.732 -0.706 -0.101  0.050 -1.119        -1.175       0.232
```
SPY: 2320036 contract-sessions with equal-spaced neighbours, residual |res| median 0.01 vol pts, p99 0.8; executable fly arbitrage after fees: 2 (0.000%), median credit $0.014/sh on 2 sessions; next-session arb persists 0%
SPY rich thr 2 vol pts: n 348 on 120 sessions, median next-session residual / today -0.00 (share fully reverted, ratio < 0.5: 97%), median half-spread of K $0.323 vs median mid P&L $0.226
SPY cheap thr 2 vol pts: n 378 on 115 sessions, median next-session residual / today 0.00 (share fully reverted, ratio < 0.5: 96%), median half-spread of K $0.075 vs median mid P&L $0.256
SPY rich thr 4 vol pts: n 60 on 11 sessions, median next-session residual / today 0.00 (share fully reverted, ratio < 0.5: 100%), median half-spread of K $0.723 vs median mid P&L $0.508
SPY cheap thr 4 vol pts: n 69 on 9 sessions, median next-session residual / today 0.00 (share fully reverted, ratio < 0.5: 99%), median half-spread of K $0.115 vs median mid P&L $0.507

## Tests (session-clustered mean P&L per outlier trade; BH across all rows)

```
                                        test     m_is   t_is   m_oos  t_oos    m_all  t_all  n_all         q  pass
         QQQ rich >= 2vp dte<=7 mid P&L $/sh  0.06129  3.041  0.2747  6.985   0.1974  7.114    806 2.783e-12  True
  QQQ rich >= 2vp dte<=7 executable P&L $/sh  -0.2886 -3.107 -0.5171 -6.934  -0.4344 -7.373    806 5.219e-13  True
        QQQ rich >= 2vp dte8-45 mid P&L $/sh   0.4308  7.807  0.5574  12.99   0.5125  14.98   1204         0  True
 QQQ rich >= 2vp dte8-45 executable P&L $/sh  -0.8233 -7.493  -1.035 -9.971  -0.9602 -12.34   1204         0  True
        QQQ cheap >= 2vp dte<=7 mid P&L $/sh   0.0624  3.336  0.1972  5.858   0.1577  6.301    940 6.321e-10  True
 QQQ cheap >= 2vp dte<=7 executable P&L $/sh  -0.3075 -3.786 -0.4576 -6.724  -0.4136 -7.679    940 5.684e-14  True
       QQQ cheap >= 2vp dte8-45 mid P&L $/sh   0.3331  6.851  0.4702  12.22    0.419  13.69   1321         0  True
QQQ cheap >= 2vp dte8-45 executable P&L $/sh  -0.6708 -6.359 -0.8294 -8.421  -0.7702 -10.51   1321         0  True
         QQQ rich >= 4vp dte<=7 mid P&L $/sh   0.3608  2.836  0.4733  8.115   0.4642  8.522    328         0  True
  QQQ rich >= 4vp dte<=7 executable P&L $/sh   -1.006 -2.068 -0.6397 -6.838  -0.6695 -7.145    328 2.408e-12  True
        QQQ rich >= 4vp dte8-45 mid P&L $/sh   0.6984  4.625  0.7928  13.63   0.7728  13.92    405         0  True
 QQQ rich >= 4vp dte8-45 executable P&L $/sh  -0.7749 -4.177 -0.9004 -9.128  -0.8738 -10.08    405         0  True
        QQQ cheap >= 4vp dte<=7 mid P&L $/sh   0.1377  2.338  0.4076   6.41   0.3668  6.531    347 1.492e-10  True
 QQQ cheap >= 4vp dte<=7 executable P&L $/sh   -0.494 -2.412 -0.5553  -5.71  -0.5461  -6.24    347 8.726e-10  True
       QQQ cheap >= 4vp dte8-45 mid P&L $/sh   0.7165   5.47  0.7443  11.52    0.739  12.86    387         0  True
QQQ cheap >= 4vp dte8-45 executable P&L $/sh    -1.01 -3.459 -0.7259 -6.498  -0.7797 -7.363    387 5.219e-13  True
         SPY rich >= 2vp dte<=7 mid P&L $/sh  0.02612  2.562 0.07444   2.15  0.03752  3.297    147  0.001157  True
  SPY rich >= 2vp dte<=7 executable P&L $/sh -0.07653 -3.206 -0.1151 -2.761 -0.08562  -4.14    147 4.438e-05  True
        SPY rich >= 2vp dte8-45 mid P&L $/sh    0.346  3.829  0.6291  5.169   0.5024  6.213    201 9.252e-10  True
 SPY rich >= 2vp dte8-45 executable P&L $/sh  -0.9073 -3.596 -0.6473  -4.36  -0.7636  -5.49    201 6.435e-08  True
        SPY cheap >= 2vp dte<=7 mid P&L $/sh  0.01743  2.424   0.104  2.149  0.03741  2.894    158  0.004346  True
 SPY cheap >= 2vp dte<=7 executable P&L $/sh -0.06753 -3.107 -0.1626 -2.026 -0.08946 -3.572    158 0.0004366  True
       SPY cheap >= 2vp dte8-45 mid P&L $/sh   0.3288   3.79  0.4722  4.954   0.4081  6.221    220 9.252e-10  True
SPY cheap >= 2vp dte8-45 executable P&L $/sh  -0.8259 -3.243 -0.7902 -5.208  -0.8061 -5.769    220 1.342e-08  True
         SPY rich >= 4vp dte<=7 mid P&L $/sh   0.1853  1.047  0.4515   2.75   0.2994   2.39     22   0.01797 False
  SPY rich >= 4vp dte<=7 executable P&L $/sh  -0.2598  -1.17 -0.3335 -2.497  -0.2913 -2.244     22   0.02566 False
        SPY rich >= 4vp dte8-45 mid P&L $/sh    1.302  3.755  0.9507  3.278    1.082   4.99     38 9.206e-07  True
 SPY rich >= 4vp dte8-45 executable P&L $/sh   -1.206 -3.091 -0.6606 -4.032  -0.8651 -4.569     38  6.83e-06  True
        SPY cheap >= 4vp dte<=7 mid P&L $/sh   0.3358    NaN  0.3751    NaN   0.3555  2.452     16   0.01566 False
 SPY cheap >= 4vp dte<=7 executable P&L $/sh  -0.6627    NaN -0.4473    NaN   -0.555 -1.855     16   0.06354 False
       SPY cheap >= 4vp dte8-45 mid P&L $/sh    1.069    NaN  0.7767  3.621   0.8497  4.856     53 1.744e-06 False
SPY cheap >= 4vp dte8-45 executable P&L $/sh   -1.284    NaN  -0.657 -3.552  -0.8136 -4.221     53 3.245e-05 False
```

**Verdict:** outliers normalize (mid-to-mid P&L > 0 passes in 13/16 rows) but are not tradable: executable P&L < 0 passes in 13/16 rows, positive in none (0). The dislocations are the quoted spread, not mispricing; hard fly arbitrage ~0.

