# ttt_41_liquidity

Item 41, options liquidity deterioration (QQQ, SPY replication; 16:15 EOD only). Wheel bucket = puts |delta| 0.15-0.25,
5-9 DTE (calls 0.40-0.60 for the call leg). Daily bucket median relative spread (ask-bid)/mid over valid quotes (bid > 0,
ask >= bid; crossed/one-sided removed; 'traded' variant also drops volume == 0 contracts as stale). Abnormal spread = log(rs /
prior-21-session median). To separate underlying volatility from liquidity, log rs is regressed on log ATM IV, log |return| of
the day and log bucket premium (tick-size effect) on IS 2020-23 only, applied unchanged to OOS: the residual is the liquidity
part. Tests: (a) does a wide residual (top quintile) predict next-session |return| / (IV/sqrt 252) beyond IV, (b) next-session
spread persistence, (c) wheel trade: sell the 0.20-delta ~7-DTE put at the bid, hold to expiry (P&L per strike notional, fee
0.65): wide-day trades vs the rest (skipping them = losing their P&L), and a weekly-cycle curve that waits (up to 4 sessions)
instead of selling on a wide day vs always selling; Sharpe and Omega per cycle.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_41_liquidity.py
shortcut: no time-of-day dimension (EOD only; the 'same time of day' comparison needs intraday chains) and the 16:15 closing
  NBBO is wider than the tradable 15:50 quote, so levels overstate cost; the relative ranking is what is tested.

QQQ: sessions 1630 (2020-01-03..2026-12-21), median rel spread put bucket 2.7% (traded-only 2.7%), call bucket 1.7%; IS fit log rs = -3.00 + 0.27 log IV + 0.004 log|r| + -0.21 log premium; corr(abn, resid) 0.76

QQQ put trade P&L (% notional), wide-residual days:
```
         n    q10    q50    q90     win   mean  mean_ex_top5  top5_share
IS   177.0 -0.813  0.323  0.736  84.746  0.081         0.006      93.129
OOS  153.0 -0.619  0.336  0.592  86.928  0.065         0.029      56.766
all  330.0 -0.689  0.329  0.645  85.758  0.074         0.007      91.287
```
other days:
```
          n    q10    q50    q90     win   mean  mean_ex_top5  top5_share
IS    708.0 -0.386  0.377  0.649  87.429  0.161         0.126      25.471
OOS   586.0 -0.463  0.296  0.479  87.372  0.102         0.072      32.606
all  1294.0 -0.418  0.327  0.589  87.403  0.134         0.100      29.372
```
SPY: sessions 1751 (2020-01-03..2026-12-21), median rel spread put bucket 1.6% (traded-only 1.6%), call bucket 0.9%; IS fit log rs = -2.84 + 0.63 log IV + 0.010 log|r| + -0.57 log premium; corr(abn, resid) 0.82

## Tests (wide minus normal days, Welch t; BH across all rows)

```
                                                          test     m_is    t_is    m_oos   t_oos    m_all   t_all  n_all         q  pass
                         QQQ wide resid: next |r| / IV-implied  0.06902   1.217   0.1571   2.581   0.1101   2.657    334   0.01128 False
       QQQ wide abn (raw, top quintile): next |r| / IV-implied 0.004931  0.0941   0.1616   2.643  0.08101   2.014    346   0.05507 False
                QQQ wide resid: next-session log spread change  -0.3524  -9.347  -0.7713  -8.668  -0.5477  -11.64    334         0  True
   QQQ wide resid: put trade P&L % notional (expiry-clustered) -0.03961 -0.3713 -0.04595 -0.4879 -0.04244 -0.5998    285    0.5487 False
QQQ wide resid: half-spread cost % notional (expiry-clustered)  0.01066   4.302   0.0323   5.662  0.02192   6.761    285 4.563e-11  True
                         SPY wide resid: next |r| / IV-implied  0.08429   1.672    0.117   2.533   0.0881   2.728    557   0.01062 False
       SPY wide abn (raw, top quintile): next |r| / IV-implied   0.1276   2.444   0.1274   2.304   0.1267   3.348    367  0.001628  True
                SPY wide resid: next-session log spread change  -0.2975   -9.67  -0.4034    -9.3  -0.3232  -12.02    557         0  True
   SPY wide resid: put trade P&L % notional (expiry-clustered) -0.08557 -0.7358 -0.07827  -1.457 -0.07875  -1.578    504    0.1273 False
SPY wide resid: half-spread cost % notional (expiry-clustered) 0.005607   5.383 0.003133   4.054 0.003752   5.999    504 4.976e-09  True
```

## Weekly put cycles, 1x notional (no leverage, cash 0%)

| curve | cycles | CAGR % | Sharpe | Omega | MaxDD % |
|---|---|---|---|---|---|
| QQQ always IS | 151 | 5.6 | 1.03 | 1.61 | -12.0 |
| QQQ always OOS | 127 | 3.6 | 0.62 | 1.38 | -8.2 |
| QQQ wait-if-wide IS | 141 | 2.3 | 0.32 | 1.22 | -16.1 |
| QQQ wait-if-wide OOS | 120 | 7.7 | 1.95 | 2.34 | -4.5 |
| SPY always IS | 169 | 6.3 | 1.14 | 1.82 | -8.4 |
| SPY always OOS | 127 | 0.3 | 0.07 | 1.05 | -10.9 |
| SPY wait-if-wide IS | 162 | 3.6 | 0.60 | 1.42 | -12.8 |
| SPY wait-if-wide OOS | 106 | 5.3 | 1.87 | 2.54 | -3.3 |

**Verdict:** passes: QQQ wide resid: next-session log spread change; QQQ wide resid: half-spread cost % notional (expiry-clustered); SPY wide abn (raw, top quintile): next |r| / IV-implied; SPY wide resid: next-session log spread change; SPY wide resid: half-spread cost % notional (expiry-clustered).

