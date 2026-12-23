# Managed-futures trend proxy on asset-class ETFs — REFUTED

Script: `engine/experiments/swing_wheel/etf_trend.py`. Tests whether buying futures data is worth it, using 22 ETFs as proxies
(equity, Treasuries, credit, TIPS, gold, silver, commodities, oil, gas, ags, dollar, EUR, JPY, CHF, REITs), cached 2016-12 to 2026-12.
Time-series momentum: sign of the past L-day return, 10%/yr vol target per asset, long or short, Friday rebalance, 5 bp/side, borrow 1%/yr.
(The printout's "2006-19" column is 2017-19: history starts 2016-12; label fixed in the script.)

| L | alone ex Sharpe all | 2017-19 | IS 2020-23 | OOS 2024+ | vol | corr to stack |
|---|---|---|---|---|---|---|
| 252 | 0.18 | 0.48 | 0.22 | 0.04 | 11.2% | 0.05 |
| 126 | 0.07 | 0.34 | 0.47 | -0.69 | 11.6% | -0.08 |
| 63 | -0.20 | 0.24 | -0.07 | -0.71 | 11.9% | -0.10 |

Stack + 0.5x (ex Sharpe all / IS / OOS): L=252 2.04 / 2.38 / 1.68; L=126 2.10 / 2.62 / 1.53; L=63 1.99 / 2.38 / 1.56. Stack 2.18 / 2.41 / 1.91.
Larger weights are worse (1x: 1.60-1.79; 2x: 0.95-1.24).

Verdict: trend on these markets earned ~0 since 2017 (matches the weak 2010s/2024+ record of managed futures). Uncorrelated but not
positive, so it dilutes the stack. Buying futures history for trend is not justified by this proxy (carry was not tested).
