# ttt_65_american_european

Item 65, American vs European model disagreement on the wheel's picks (QQQ, SPY replication; 16:15 EOD chains). Every
session, the expiry closest to 7 DTE (3-12): puts with BS |delta| 0.08-0.40 and calls 0.30-0.70 (the wheel's 0.20 put and 0.50
call neighbourhoods), re-priced with the IBKR-style tree (engine/vol.tree_iv_delta: CRR 100 steps, early exercise, cached
discrete dividends escrowed, ex-date 09:30). Per session: does the 0.20-delta put / 0.50-delta call strike change between BS
and tree (strike selection), IV gap tree-BS in vol pts (signal level), and where the pick changes, the paired P&L difference
of the two picks (sell at the bid, hold to expiry, % of strike, fee 0.65). Split by whether an ex-dividend date falls before
the expiry (the only time the models should differ much at 7 DTE). Week-clustered t, IS 2020-23 / OOS 2024+, BH across the item.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_65_american_european.py
shortcut: liquidity filter as live (spread <= 10% mid + 0.05); 'rejects a plausible signal' is covered by the IV gap (any IV
  threshold signal moves by it), not by replaying each signal; calls held to expiry ignore early assignment before ex-date.

QQQ put 0.20 no ex-div: sessions 1603, pick changes 1.5% (tree strike higher 1.0%, lower 0.5%), ATM IV gap tree-BS median -0.06 vp (q10 -0.11, q90 -0.02), at the pick 0.01 vp
QQQ put 0.20 ex-div inside: sessions 135, pick changes 31.1% (tree strike higher 1.5%, lower 29.6%), ATM IV gap tree-BS median -1.07 vp (q10 -1.45, q90 -0.81), at the pick -0.72 vp

QQQ put, P&L tree pick - BS pick on changed sessions (% K):
```
        n    q10    q50    q90     win   mean  mean_ex_top5  top5_share
IS   39.0 -0.057  0.040  0.159  56.410  0.044         0.027      40.442
OOS  24.0 -0.039 -0.024  0.139  33.333  0.007         0.001      91.290
all  63.0 -0.049 -0.021  0.139  47.619  0.030         0.010      67.268
```

QQQ call 0.50 no ex-div: sessions 1604, pick changes 0.1% (tree strike higher 0.0%, lower 0.1%), ATM IV gap tree-BS median -0.01 vp (q10 -0.04, q90 0.04), at the pick -0.01 vp
QQQ call 0.50 ex-div inside: sessions 136, pick changes 27.9% (tree strike higher 0.0%, lower 27.9%), ATM IV gap tree-BS median 0.90 vp (q10 0.23, q90 1.35), at the pick 0.90 vp
SPY put 0.20 no ex-div: sessions 1604, pick changes 2.1% (tree strike higher 0.8%, lower 1.2%), ATM IV gap tree-BS median -0.06 vp (q10 -0.10, q90 -0.02), at the pick -0.00 vp
SPY put 0.20 ex-div inside: sessions 145, pick changes 75.9% (tree strike higher 7.6%, lower 68.3%), ATM IV gap tree-BS median -2.57 vp (q10 -3.35, q90 -2.09), at the pick -1.75 vp
SPY call 0.50 no ex-div: sessions 1603, pick changes 0.2% (tree strike higher 0.0%, lower 0.2%), ATM IV gap tree-BS median -0.01 vp (q10 -0.03, q90 0.02), at the pick -0.01 vp
SPY call 0.50 ex-div inside: sessions 146, pick changes 58.2% (tree strike higher 0.0%, lower 58.2%), ATM IV gap tree-BS median 2.32 vp (q10 0.32, q90 3.30), at the pick 2.32 vp

## Tests (week-clustered; BH across all rows)

```
                                                   test      m_is    t_is     m_oos  t_oos     m_all    t_all  n_all         q  pass
                          QQQ P nodiv: pick-change rate    0.0199   3.955  0.006944  2.268   0.01441    4.515   1603 1.086e-05  True
                     QQQ P nodiv: ATM IV gap tree-BS vp  -0.05632  -27.56   -0.0726 -56.53  -0.06322   -46.22   1603         0  True
QQQ P nodiv: P&L tree pick - BS pick % K (changed only)   0.03877   1.961   0.05866  1.709    0.0435    2.586     24   0.01552 False
                          QQQ P exdiv: pick-change rate    0.2278   4.358     0.375  5.234    0.2867    6.544    135  1.31e-10  True
                     QQQ P exdiv: ATM IV gap tree-BS vp    -1.095  -13.42    -1.028 -19.82    -1.068   -20.24    135         0  True
QQQ P exdiv: P&L tree pick - BS pick % K (changed only)   0.04789   1.167  -0.01579 -1.824   0.01743   0.7787     39    0.5234 False
                          QQQ C nodiv: pick-change rate  0.001263       1         0    NaN  0.000731        1   1604    0.4231 False
                     QQQ C nodiv: ATM IV gap tree-BS vp -0.004111  -2.274  -0.01575  -16.7 -0.009013   -7.765   1604 2.132e-14  True
QQQ C nodiv: P&L tree pick - BS pick % K (changed only)  -0.08785     NaN       NaN    NaN  -0.08785      NaN      1         1 False
                          QQQ C exdiv: pick-change rate    0.1861   3.631     0.375  5.989    0.2617    6.143    136 1.617e-09  True
                     QQQ C exdiv: ATM IV gap tree-BS vp     0.901   12.42    0.7728  20.61    0.8497    18.11    136         0  True
QQQ C exdiv: P&L tree pick - BS pick % K (changed only)  -0.04664 -0.7201   -0.0378 -1.378  -0.04222   -1.233     34    0.3073 False
                          SPY P nodiv: pick-change rate   0.01914   4.319   0.02436  2.997   0.02137    4.973   1604 1.217e-06  True
                     SPY P nodiv: ATM IV gap tree-BS vp  -0.06324  -8.905  -0.07409  -64.9  -0.06788   -16.55   1604         0  True
SPY P nodiv: P&L tree pick - BS pick % K (changed only)   0.02169   1.425  -0.03016 -25.01 0.0009496  0.09314     32    0.9905 False
                          SPY P exdiv: pick-change rate    0.7656   14.56    0.7326   10.3    0.7515    17.71    145         0  True
                     SPY P exdiv: ATM IV gap tree-BS vp    -2.833  -24.28    -2.274 -34.23    -2.593      -32    145         0  True
SPY P exdiv: P&L tree pick - BS pick % K (changed only)   0.03889  0.8449  -0.01273 -1.493   0.01763   0.6449    107    0.5931 False
                          SPY C nodiv: pick-change rate  0.002153   1.409  0.002564  1.419  0.002329    1.998   1603    0.0686 False
                     SPY C nodiv: ATM IV gap tree-BS vp -0.003341  -2.805  -0.01299 -18.89 -0.007464   -9.535   1603         0  True
SPY C nodiv: P&L tree pick - BS pick % K (changed only)  -0.00175     NaN -0.005748    NaN -0.003749 -0.06373      4    0.9905 False
                          SPY C exdiv: pick-change rate    0.3906   5.577    0.4236  4.622    0.4048     7.28    146 7.983e-13  True
                     SPY C exdiv: ATM IV gap tree-BS vp     1.668   7.001     1.261  6.137     1.494     9.16    146         0  True
SPY C exdiv: P&L tree pick - BS pick % K (changed only)  -0.02604 -0.3927  -0.03864 -1.377  -0.03126  -0.7807     82    0.5234 False
```

**Verdict:** the models disagree mechanically (rate/gap rows are descriptive, a nonzero rate 'passes' trivially); decision-relevant P&L difference of the pick passes in no row.

