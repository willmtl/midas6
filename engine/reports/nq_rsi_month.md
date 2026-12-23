# Peak Algo Nasdaq RSI mean reversion with month exclusions (video jsbHljeHh4w, "strategy of the month July 2026"), 2026-12-23: REFUTED as an edge to add

**Claim:**
- One NQ contract, daily bars, 2010-2026.
- Profit factor 5.18 (long 6.04, short 2.66), with 15 of 16 years green.
- Rules: long when the close is above SMA250 and RSI is oversold, exiting when RSI recovers. The mirror short applies below SMA250.
- Month exclusions: no long entries in February, no short entries in April.
- The RSI lengths and levels were only shown on screen.

**Our test (`engine/experiments/nq_rsi_month.py`, `nq_rsi_month.txt`):**
- Grid: RSI 2/3/5/14 with 2-3 level pairs each, the month filter on and off, filled at the signal close (as stated) or at the next close.
- Instrument: QQQ adjusted as the NQ proxy, 1 bp a side, 2010-2026. IS 2010-23, OOS 2024+.

**Results:**
- The best row is RSI2 < 15 / exit > 70 with months excluded, at the stated close: Sh 0.88, CAGR 9.7%, DD -16%; IS 0.82, OOS 1.12.
  - Filled at the next close it drops to Sh 0.65 (IS 0.56).
- QQQ buy & hold is Sh 0.86 / CAGR 17.2%.
- Long profit factors are 2.3-3.3 on RSI2/3, about 10+ on RSI14 (29 trades). We never get 5-6 on a real trade count.
- Shorts: 13-36 trades in 16 years, summing -18% to +23% depending on the levels. Even our best short row (+23%) is 16 trades. The PF 2.66 short side does not reproduce robustly.
- The month exclusion adds 0.1-0.3 Sharpe in every row. It was chosen in-sample, which the video's own commenter flags as overfit.
- Tails: the top 5% of trades = 22-44% of the total. The long side is broad-based (win rate 68-81%), which is the known RSI2 dip-buy effect.

## Verdict
- This is the well-known Connors-style RSI2 long dip-buy plus a fitted month filter.
- On its own it is below buy & hold in CAGR, at a similar Sharpe.
- The short side has too few trades to count as an edge.
- Our live QQQ wheel already sells puts into the same dips. Like other dip-buy streams (deep pullback, RSI<30 hold), it overlaps the core rather than diversifying it.
- Not adopted.
