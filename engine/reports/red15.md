# First red 15-minute candle, second closes below it: short to late day (video zqr_tq5_Pfc), 2026-12-23: REFUTED

Claim (Nifty, Jan-Aug 2026): if the first 15-minute candle is red and the next closes below its low, short at that close.
Stop on a 15-minute close above the first candle's high; else exit at 2:45 (45 minutes before the close). 27 trades, win 63%,
mean +0.07% a trade; the profit came from selling ATM options (theta), not the index move.

Test: `engine/experiments/red15.py`, raw output `engine/reports/red15.txt`.
- QQQ / SPY / IWM regular-session 15-minute bars (Polygon 1-minute bars, aggregated), 2020-2026.
- Entry at the 9:45 bar's close. Exits at 15:00 (the same 60 minutes before the close as his 2:45) or at 16:00.
- 1 bp a side. Mirror long (green first bar, second closes above its high) as a control.

| short, out 15:00 | n | win | mean / trade | t |
|---|---|---|---|---|
| QQQ | 269 | 46% | +0.003% | +0.06 |
| SPY | 279 | 40% | -0.052% | -1.22 |
| IWM | 302 | 47% | +0.008% | +0.16 |

- 16:00 exits: QQQ +0.035% (t +0.56), SPY -0.056%, IWM +0.002%.
- 2026 alone (his window) is positive on QQQ (+0.055%, 42 trades) and SPY (+0.077%, 41), both t < 1. A lucky sample:
  on 2020-25 the same rule is flat or negative.
- The mirror long: QQQ +0.05% all but -0.005% OOS 2024+, IWM negative. No direction carries.
- Medians are negative (QQQ -0.04%); win rates are 40-48%, not 63%.
- Tails: what positive total exists is a few large trend days (QQQ short: top 5% of trades = 30x the total).

Verdict: no edge in the index move. His result is 27 trades from one 8-month window, plus option-selling theta that
our wheel already harvests.
