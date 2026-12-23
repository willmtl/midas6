## Sharpe-3 status after round 29 (2026-12-23): not reached, and what reaching it would take

- **Target math.** p4 has OOS Sharpe 2.53. Adding a stream with Sharpe s and correlation 0 at the best weight gives sqrt(2.53² + s²). Reaching 3 OOS needs s ≥ 1.61 at correlation 0; at correlation 0.2 it needs s ≈ 2.1.
- **Search so far.** 29 rounds, well over 150 candidate streams, all with selection and weights fitted on IS (2020-03-03..2022) only:
  - wheels on 50 stocks and 14 ETFs;
  - mean reversion, pairs, and crypto / CTA trend;
  - alternative-strategy ETFs (net of financing);
  - calendar and overnight effects, intraday momentum;
  - point-in-time factors, reversal, earnings drift and the announcement premium;
  - insider buys, news sentiment, pre-FOMC;
  - IV signals, straddles and calendars, dispersion, 0DTE condors;
  - timed short vol;
  - pooled baskets of all the weak streams.
- **Best results.** The highest OOS Sharpe of any low-correlation stream (|corr p4| < .2) with enough history is about 1.0 (0DTE condor 0.96, IS 0.68). None comes near 1.61. The best honest blend is p4 + .5 earnings yield, OOS 2.62. Sharpe 3 appears only with hindsight weights (round 7: IS-fit drops to OOS 1.34).
- **Data still unused.** These need a subscription the keys don't have:
  - ThetaData Pro flat files: full option-chain history for many names, enabling cross-sectional option strategies at scale;
  - ThetaData stock Value: intraday stock bars beyond EODHD's 12 ETFs;
  - futures term-structure / carry data (roll yields across commodities and rates);
  - short-interest / borrow data (EODHD has none).
- **Conclusion.** This is not a proof that Sharpe 3 is impossible. With the data now available, no stream close to the needed Sharpe 1.6 at low correlation has been found. The next step needs one of the data sources above.
