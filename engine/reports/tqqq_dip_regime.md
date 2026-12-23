# tqqq_dip_regime: TQQQ dip buying + SPY core (video 6F95jzSCeTY)

Claim: buy TQQQ after a few down days and sell on a short bounce. Hold 60% SPY always, plus a TQQQ sleeve of 40% when SPY > SMA200 and 50% below it, "because mean reversion is stronger in downtrends".

Test:
- Entry: 3 down QQQ closes; buy the close.
- Exit: the first close above the prior high.
- Instruments: QQQ, and a synthetic 3x QQQ (3x the daily return minus a 0.95%/yr fee) from 1999, so 2000-02 and 2008 are included.
- Costs: 2 bp a trade (6 bp for 3x).
- Benchmark: the video's book vs 60% SPY + 40% QQQ buy and hold.

Numbers: `tqqq_dip_regime.txt`.

- **The dip edge replicates.** QQQ 1x when SPY > SMA200: PF 3.36 / 2.68 / 1.70 / 2.34 by era (99-13 / 14-19 / 20-23 / 24+), win rate 72-81%. This is the same 3-down-days / RSI2 dip the QQQ wheel already holds through down+intra (ovn_oversold, mr_entries).
- **"Stronger below SMA200" is true only for the average.**
  - Below SMA200 the 3x mean is +4.33% a trade vs +1.90% above, but the worst trade is -48.1% (2000-02 / 2008) vs -22.8%.
  - Since 2014 there are only 9 / 20 / 2 trades below SMA200 per era, and in 14-19 they lose (1x PF 0.76).
  - Most of the claim's weight rests on 99-13.
- **The book beats 60/40 buy and hold in most eras.** CAGR 24.7 / 11.0 / 23.8 / 19.8% vs 3.4 / 12.2 / 13.4 / 16.6%. It is behind in 14-19.
  - Without its 10 best days: 10.2 / 0.3 / 2.7 / -1.8%. The extra return since 2014 sits in a handful of 3x rebound days.
  - Max drawdown is -47.9% (99-13).

**Verdict:** nothing new for us. The edge is the known QQQ dip the wheel already trades. The 3x sleeve is extra leverage on the same days, and the stack is already at 1.5x. The regime tilt to bigger size below SMA200 adds a -48% single-trade tail for few trades since 2014. Not added.

Caveat: synthetic 3x ignores TQQQ's swap costs and tracking error beyond the fee, which flatters 3x slightly.
