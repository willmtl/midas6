# Sharpe-3 round 20 (2026-12-22): point-in-time equity factors, a small real gain, not 3
- Data: SEC EDGAR FinancialReport with avail_date = the real filing date (no look-ahead), and DB candles that include delisted names (3,704 tickers in 2020 vs 1,959 now). Universe: top 1000 by 60-day median dollar volume, price > $5. Monthly rebalance; long top quintile, short bottom quintile; 10 bp per side on turnover. Code: `backend/sharpe3_factors.py` → `_eq_factor.csv`; blend in `backend/sharpe3.py` round 20.
- Standalone, vol-scaled to 10% (Sharpe):

| factor | all | IS 2020-22 | OOS 2023+ | corr with p4 |
|---|---|---|---|---|
| earnings yield (TTM NI / mcap) | 0.37 | 0.51 | 0.25 | -0.15 |
| gross profitability (TTM GP / assets) | 0.35 | 0.43 | 0.28 | -0.04 |
| momentum 12-1 | -0.01 | -0.17 | 0.18 | -0.17 |
| composite (rank mean) | 0.47 | 0.67 | 0.26 | -0.10 |

- p4 + k·factor with k picked on IS, scored on OOS (p4 alone is 2.53): earnings yield (k .5) 2.62; gross profitability (k .25) 2.57; momentum (k .25) 2.56; composite (k .5) 2.61.
- Tail check for p4 + .5 earnings yield vs p4: OOS 2.62 vs 2.53; OOS minus its 10 best days 2.21 vs 2.10; weekly OOS 2.79 vs 2.69; IS 3.07 vs 2.95. The gain holds in the tails because the factor has a negative correlation with p4; it does not come from a few big days.
- Verdict: this is the first sleeve since round 4 to improve p4 out of sample, but only by about +0.09. Reaching 3 needs a stream with Sharpe ≥ 1.74 at zero correlation, and these factors are about 0.25 OOS. This is a candidate addition to p4, not a path to 3.

