# SPY wave chaser (video zzLYYoVRQ-Y)

**Rule.** Signal when the close is above the close 15 bars ago and below the close 10 bars ago. Buy at the next open. Target is entry + 2.5 × ATR(14), stop is entry - 5 × ATR(14). If neither is hit, sell at the open after 5 bars.

**What the video claimed (2004-2025):** about 10 trades a year, +0.41% per trade, PF 1.55, 62% win rate, max drawdown 13.3%.

**What we assumed.** Split-adjusted daily Polygon bars, 2004-01 to 2026-11. No costs. Cash earns 0. Simulator shared with `volume_reverter.py`. Script `engine/experiments/wave_chaser.py`, raw output in `wave_chaser.txt`.

**Results.** `w/o best 5%` is the CAGR with the best 5% of trades removed.

| | Trades | Mean | Median | Win | PF | CAGR | w/o best 5% | Max DD | Exposure | Buy-hold |
|---|---|---|---|---|---|---|---|---|---|---|
| SPY | 240 | +0.35% | +0.70% | 63% | 1.52 | +3.5% | +1.3% | -10.8% | 24% | +8.6% |
| SPY 2004-14 | 115 | +0.44% | +0.89% | 65% | 1.68 | +4.4% | +2.4% | -7.4% | 24% | +5.7% |
| SPY 2015-26 | 125 | +0.27% | +0.63% | 62% | 1.39 | +2.7% | +0.6% | -10.8% | 23% | +11.3% |
| QQQ 2015-26 | 128 | -0.01% | +0.58% | 58% | 0.99 | -0.6% | -2.8% | -26.7% | 24% | +16.9% |
| IWM | 257 | +0.28% | +0.71% | 58% | 1.25 | +2.5% | -0.7% | -26.3% | 25% | +7.2% |
| DIA | 240 | +0.17% | +0.58% | 62% | 1.26 | +1.6% | -0.3% | -16.2% | 24% | +7.1% |

- **Baseline.** Any SPY 5-bar hold averages +0.19% (median +0.34%, 59% win). The signal adds about 0.15% a trade on SPY. After 2015 it adds about 0.08%, which is less than costs plus the return we give up while out of the market. On QQQ after 2015 the edge is zero.
- **The stop barely matters.** At 5 × ATR it rarely triggers: on SPY it lifts CAGR from +3.3% to +3.5% and cuts max drawdown from -15.7% to -10.8%.
- **SPY years.** 4 of 23 down. 2008 (+15.9%), 2006 and 2021 carry most of the gain.
- **Compared with the volume reverter.** It is about half as good per trade (+0.35% against +0.78%) at the same exposure. It is also mostly the same pullback-in-uptrend idea.

**Verdict.** Roughly replicates on SPY but weak: about 1.3% CAGR without the best 5% of trades, and it fades after 2015. Not adopted.
