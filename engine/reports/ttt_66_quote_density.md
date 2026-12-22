# ttt_66_quote_density

Item 66, volatility signal sensitivity to quote density (QQQ, SPY replication; 16:15 EOD chains). Same session, same quotes,
fewer contracts: the wheel's IV inputs computed from (a) every valid strike, (b) the $5 grid only (strikes divisible by 5, what
a coarse snapshot or a strike-limited request returns), (c) a random half of the strikes (seeded). Signals: ~7-DTE ATM IV
(linear in strike between the OTM put below and the OTM call above S), the 0.20-delta put's IV, the 0.20-delta put strike, and
two decisions built on them: IV z-score (vs trailing 60 sessions of the same estimator) > 1, and IV / RV20 > 1.2. Reported:
signal difference thin - full (vol pts), decision flip rate, strike change rate. Session-clustered t of the difference
(week clusters), IS 2020-23 / OOS 2024+, BH across the item.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_66_quote_density.py
shortcut: thinning is applied to an EOD snapshot that is already synchronized (16:15); the 'market did not change' premise
  is exact here, so any difference is the estimator's, not the market's.

QQQ grid5 vs full: sessions 1750 (thin chain unusable 0.1%); ATM IV diff median 0.01 vp, |diff| q90 1.54, max 28.78; 0.20-delta put IV |diff| q90 0.98 vp; 0.20-delta strike changes 76.5%; z>1 decision flips 3.3% (of 348 full-chain signal days), IV/RV>1.2 flips 3.8%
QQQ half vs full: sessions 1752 (thin chain unusable 0.0%); ATM IV diff median 0.00 vp, |diff| q90 1.16, max 15.47; 0.20-delta put IV |diff| q90 0.72 vp; 0.20-delta strike changes 51.0%; z>1 decision flips 2.5% (of 348 full-chain signal days), IV/RV>1.2 flips 2.7%

SPY grid5 vs full: sessions 1752 (thin chain unusable 0.0%); ATM IV diff median 0.00 vp, |diff| q90 1.44, max 10.95; 0.20-delta put IV |diff| q90 1.02 vp; 0.20-delta strike changes 77.2%; z>1 decision flips 2.4% (of 340 full-chain signal days), IV/RV>1.2 flips 4.0%
SPY half vs full: sessions 1752 (thin chain unusable 0.0%); ATM IV diff median 0.00 vp, |diff| q90 0.91, max 10.81; 0.20-delta put IV |diff| q90 0.63 vp; 0.20-delta strike changes 50.4%; z>1 decision flips 1.8% (of 340 full-chain signal days), IV/RV>1.2 flips 2.4%


## Tests (week-clustered; BH across all rows)

```
                                    test      m_is    t_is     m_oos   t_oos    m_all   t_all  n_all         q  pass
      QQQ grid5: ATM IV thin - full (vp)      0.04  0.7006  0.002308  0.0582  0.02389  0.6493   1750    0.5899 False
    QQQ grid5: |ATM IV thin - full| (vp)      0.77   11.67     0.553   15.74   0.6773   16.52   1750         0  True
       QQQ grid5: z>1 decision flip rate    0.0335   5.688   0.03013   4.929  0.03202   7.531   1710 8.921e-14  True
QQQ grid5: 0.20-delta strike change rate    0.7778   59.32    0.7436   40.43   0.7632   70.08   1750         0  True
       QQQ half: ATM IV thin - full (vp)  0.001678 0.04454  0.002133 0.07214 0.001872 0.07499   1752    0.9402 False
     QQQ half: |ATM IV thin - full| (vp)    0.4998   12.12    0.3888    14.8   0.4523   17.22   1752         0  True
        QQQ half: z>1 decision flip rate     0.022   4.519   0.02788   4.458  0.02458   6.352   1712 3.408e-10  True
 QQQ half: 0.20-delta strike change rate    0.5294   32.05    0.4853   26.69   0.5105   41.58   1752         0  True
      SPY grid5: ATM IV thin - full (vp)    0.0212  0.6617 -0.003128 -0.1006  0.01081  0.4773   1752    0.6753 False
    SPY grid5: |ATM IV thin - full| (vp)    0.6321   16.52     0.469   13.97   0.5624   21.23   1752         0  True
       SPY grid5: z>1 decision flip rate   0.02025    4.46   0.02692   4.445  0.02317   6.298   1712 4.396e-10  True
SPY grid5: 0.20-delta strike change rate    0.7856   56.87    0.7558   44.74   0.7729   72.08   1752         0  True
       SPY half: ATM IV thin - full (vp) -0.008686 -0.3193   -0.0404   -1.61 -0.02224  -1.177   1752    0.2946 False
     SPY half: |ATM IV thin - full| (vp)    0.4022   12.49      0.34   12.24   0.3756    17.1   1752         0  True
        SPY half: z>1 decision flip rate   0.01725    3.84   0.01827   3.081   0.0177   4.892   1712 1.328e-06  True
 SPY half: 0.20-delta strike change rate    0.5045   32.54    0.5077   28.23   0.5059   43.13   1752         0  True
```

**Verdict:** rate and |diff| rows are non-negative by construction, so their 'pass' only says the effect is nonzero; the size is what matters (see the lines above). Signed ATM IV bias passes in no row.

