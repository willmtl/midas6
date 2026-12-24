# SPY volume reverter (video II_NU7lTSWw)

**Rule.** Signal when the day's volume is below its 5-day mean and the close is the lowest close of the last 5 days. Buy at the next open. Sell on a limit at entry + 2.5 × ATR(14). If the target isn't hit, sell at the open after 5 bars.

**What we assumed.** Split-adjusted daily Polygon bars, 2004-01 to 2026-11. No costs. Cash earns 0. Script `engine/experiments/volume_reverter.py`, raw output in `volume_reverter.txt`.

**What the video claimed (2004-2025):** 221 trades, +0.8% per trade, 62.9% win rate, 8.3% CAGR at 20.3% exposure, max drawdown 15.7%.

**Results.** `w/o best 5%` is the CAGR with the best 5% of trades removed.

| | Trades | Mean | Median | Win | PF | CAGR | w/o best 5% | Max DD | Exposure | Buy-hold |
|---|---|---|---|---|---|---|---|---|---|---|
| SPY | 224 | +0.78% | +0.67% | 62% | 2.25 | +7.5% | +3.6% | -13.7% | 22% | +8.6% |
| SPY 2004-14 | 119 | +0.82% | +0.75% | 61% | 2.33 | +8.7% | +4.5% | -10.9% | 25% | +5.7% |
| SPY 2015-26 | 105 | +0.73% | +0.67% | 64% | 2.16 | +6.3% | +3.2% | -13.7% | 20% | +11.3% |
| SPY, no volume filter | 512 | +0.35% | +0.48% | 60% | 1.46 | +7.2% | +0.8% | -19.9% | 51% | |
| QQQ | 258 | +0.52% | +0.64% | 61% | 1.55 | +5.3% | +1.3% | -26.1% | 26% | +13.5% |
| IWM | 294 | +0.80% | +0.88% | 62% | 1.93 | +10.0% | +5.0% | -32.9% | 30% | +7.2% |
| IWM 2015-26 | 149 | +0.52% | +0.53% | 56% | 1.53 | +6.0% | +1.2% | -31.6% | 29% | +7.2% |
| DIA | 282 | +0.23% | +0.23% | 54% | 1.28 | +2.4% | -1.4% | -18.2% | 29% | +7.1% |

For comparison, holding SPY for 5 bars starting on any day returns a mean of +0.19%, a median of +0.34%, and wins 59% of the time.

**SPY by calendar year.**
- The best year is 2008 at +44.8%, followed by 2022 at +23.8%: the strategy earns most in bear markets.
- The losing years are 2004 (-0.1%), 2009 (-2.8%), 2018 (-7.5%), and 2023 (-6.1%).

**Verdict: the claim replicates, but we don't adopt the strategy.**
- **The edge is real.** Per-trade results match the video. A trade averages 4× a random 5-day hold. The volume filter doubles the per-trade return compared with the same rule without it. The result holds out of sample (2015+) and on IWM.
- **The returns are lumpy.** Removing the best 5% of trades cuts SPY's CAGR from 7.5% to 3.6%.
- **It loses to holding the index after 2015.** From 2015 on, SPY buy-and-hold made 11.3% against the strategy's 6.3%.
- **It doesn't generalise well.** QQQ is weak and DIA is about flat.
- **It doesn't fit our stack.** It would only make sense as a use for idle cash, and our wheel keeps that cash in collateral. The strategy is long-only and needs 22% of capital at full size.
- **One possible use.** It could serve as a bear-market add-on, since 2008 and 2022 were its best years. That would be a separate test.
