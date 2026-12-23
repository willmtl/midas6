# Inside-bar breakout on large caps (video 3pXwDPbIie8)

Claim: an inside bar followed by a breakout above the mother bar's high, with the stop at the mother bar's low and a market filter, makes ~10%/yr on
S&P 500 stocks (StrategyQuant).

Test: `engine/experiments/inside_bar.py`, Polygon grouped days 2017-2026, the top 500 by dollar volume, close >= $5.
- Entry: buy stop at the mother high on the next day only.
- Stop: at the mother low.
- Exit: a close below the prior 5-bar low, or after 60 sessions.
- Results: 54,999 trades, mean hold 10.5 sessions, no costs.
- Excess is measured against the equal-weight universe over the same closes.

| subset | raw mean / median | excess mean / median / mean without top 1% | t (excess) |
|---|---|---|---|
| all | +0.15 / -1.61 | -0.55 / -1.58 / -1.08 | -15.4 |
| SPY > SMA200 | +0.02 / -1.63 | -0.40 / -1.54 / -0.94 | -9.8 |
| SPY < SMA200 | +0.51 / -1.52 | -0.99 / -1.70 / -1.50 | -13.3 |
| top-quintile compression | +0.30 / -1.67 | -0.43 / -1.64 / -1.04 | -5.0 |
| bull 2017-21 | +0.17 / -1.51 | -0.40 / -1.46 / -0.91 | -7.1 |
| bull 2022+ | -0.14 / -1.78 | -0.41 / -1.63 / -0.97 | -6.7 |

Win rate is about 29%.
- The raw mean is positive only because of market beta. Against the equal-weight universe, every subset is negative in both halves.
- The market filter does not fix it.

One bias works against the strategy: a stop hit on the entry day is assumed to come after the entry, which is pessimistic. But even so,
the median trade is -1.6%, about 3x the per-trade mean the gap would need to close.

Verdict: refuted. No trade.
