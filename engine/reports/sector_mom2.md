# sector_mom2: top-2 sector ETF momentum (50/30/20 of 3/6/12-month returns) with a 200-day SMA filter (video WjaPSFGesQg)

Video (India: sector ETFs + gold + silver, Nov 2022 - Oct 2026): top 2 gives 39% CAGR vs Nifty 7.5%, Sharpe 1.32; the video
itself says about 3/4 of the profit came from one gold trade (+75%) and one silver trade (+166%).

Test, US version (`sector_mom2.txt`): 9 sector SPDRs + GLD + SLV, 2006-04 to 2026-12, monthly, trade at the first close,
cash when SPY is below its 200-day SMA at the month end, 5 bp per unit traded. Bars are split-adjusted, not dividend-adjusted
(the same for all tickers, SPY included; it understates the sector ETFs and SPY by ~2%/yr vs GLD/SLV).
| era | top2 +SMA200 | top3 +SMA200 | top2 no filter | SPY |
|---|---|---|---|---|
| 06-13 | 13.9% / 0.90 | 13.0% / 0.95 | 5.1% / 0.34 | 4.5% / 0.31 |
| 14-19 | 2.2% / 0.23 | 3.2% / 0.32 | 3.0% / 0.28 | 9.7% / 0.77 |
| 20-23 | -0.6% / 0.06 | -0.9% / 0.02 | 6.0% / 0.37 | 10.3% / 0.54 |
| 24+ | 8.1% / 0.43 | 19.0% / 0.96 | 9.6% / 0.47 | 15.5% / 0.97 |
(CAGR / Sharpe). Full period: top 2 6.7% / 0.45 / -40% max drawdown vs SPY 8.7% / 0.53 / -57%.

- The only winning era is 2006-13, and the win there is the SMA200 filter sitting out 2008, not the ranking (no filter: 5.1%).
- Since 2014 it trails SPY in every era; 2020-23 the filter whipsaws (best-10% months carry >1000% of the gain).
- 24+ the top-3 version ties SPY with the gold/silver run, the same two trades the video's result rests on.

Verdict: refuted. The video's 39% is one 4-year window carried by the 2025 precious-metals run.
