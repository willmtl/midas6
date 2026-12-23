# vix_stretch: Connors VIX stretch (video HH95xQCKf8A, RIP Backtest short)

Rule: buy at the close when the VIX closes >= 10% above its 10-day SMA and the close is above the 200-day SMA; sell at the first close above the prior day's high. 2 bp a round trip. SPY and QQQ from 1993, per era. Numbers: `vix_stretch.txt`.

- **It replicates.** SPY 1-day stretch: PF 2.63 / 1.89 / 1.41 / 1.93 in 93-13 / 14-19 / 20-23 / 24+, wins 71-78%, mean +0.30% to +0.62% a trade, in the market 9-19% of days. QQQ is similar.
- **It is mostly the RSI(2) < 10 dip.** 61-73% of its in-market days are RSI2<10 days. RSI2<10 alone is as good or better in every era except 14-19 (SPY Sharpe 0.73 / 0.38 / 1.32 / 0.96 vs stretch 0.65 / 0.60 / 0.37 / 0.67).
- **The non-RSI2 part is weak lately.** Stretch days without RSI2<10: SPY PF 1.00 in 20-23 and 1.29 in 24+; QQQ PF 1.27 and 1.39.
- **3-day stretch:** few trades (12-33 an era) and weak since 2014 (PF 1.16-1.58), which matches the video's failed variant.

**Verdict:** a real but redundant dip signal. The live wheel already holds these nights through its down+intra rule (wheel_overnight, ovn_oversold), and what is left after RSI2 adds little since 2020. Not added.

Caveat: VIX is FRED VIXCLS (the official close), while SPY trades until 16:00, so the signal is tradable only on near-close values.
