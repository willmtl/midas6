# ovn_oversold: buy the close after oversold, sell next open / next close (video _XVib3RF9sU)

Video (Quantified Strategies, SPY since 1993, no costs): after 3 lower closes in a row, buy the close, sell next open
(661 trades, +0.13%) or next close (+0.24%); RSI(2) < 10 (741 trades, +0.14%, 62% win; +0.27% to the close).

Test: SPY/QQQ/IWM adjusted bars 1993-2026, per era, no costs (`ovn_oversold.txt`).
- Replicates on SPY/QQQ: to-open means 12-15 bp in 93-13 (t 2.2-3.7) vs 3.5-5.3 bp unconditional; 24+ 35-49 bp (t 3.1-3.4,
  top-10% share 44-56%, so not one night). To-close roughly doubles the mean (SPY RSI2 20-23 +48 bp, 24+ +45 bp).
- Weak era: 2014-19, all tickers and signals (2.9-15 bp, t <= 1.5; top-10% share 170-600%).
- IWM weaker: RSI2 to-open 24+ +8 bp t 0.6.

Verdict: real, but already in the stack. The QQQ wheel's `down+intra` rule buys shares after down days, and RESEARCH_LOG
(wheel_overnight) found the wheel already holds the high-return nights (+13.1 bp held vs -2.3 bp idle). A separate SPY
overnight leg would mostly double the same exposure on the same nights. No new leg.
