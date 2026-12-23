# USO's second move after the EIA weekly petroleum report (2026-12-23)

Script `engine/experiments/eia_uso_second_move.py`, full output `eia_uso_second_move.txt`, rows `eia_uso_second_move_rows.csv`.
Inventories: EIA API v2 weekly changes in crude (WCESTUS1) and gasoline + distillate (WGTSTUS1 + WDISTUS1). Release = Wed 10:30 ET
(Thu in holiday weeks). Signal = +1 when crude and products both draw, -1 when both build, otherwise no trade.
First reaction: 10:25 -> 10:55 bar close. Second move: 11:00 entry (10:55 close) -> 15:55 close, and -> next close. Polygon 5m USO bars, 2017-01..2026-12.
Placebo: the same windows on every 3rd non-release session.

| signed (bp) | n | mean | median | t | IS 2017-23 | OOS 2024+ | ex top 5% (t) |
|---|---|---|---|---|---|---|---|
| first move x sig (aligned) | 218 | +18.5 | +12.9 | +3.63 | +21.1 | +11.8 | +12.9 (+2.95) |
| second move 11:00 -> close x sig | 218 | -12.0 | +0.3 | -1.25 | -8.8 | -20.2 | -3.6 (-0.49) |
| second move 11:00 -> next close x sig | 218 | -26.8 | -6.3 | -1.45 | -26.9 | -26.6 | -8.7 (-0.62) |
| 11:00 -> close x sign(first move), all releases | 518 | -1.4 | 0.0 | -0.22 | +3.2 | -12.4 | +2.5 |
| aligned, first move agrees with sig | 127 | -12.1 | +7.6 | -1.03 | -12.6 | -10.9 | +6.4 |
| big first move (top quartile) | 130 | -17.8 | -12.0 | -1.08 | -14.8 | -31.4 | -2.1 |
| placebo 11:00 -> close x sign(first move) | 661 | -3.2 | 0.0 | -0.65 | +1.3 | -13.3 | -1.8 |

- The aligned inventory signal does predict the first 30 minutes (t 3.6, both halves, survives without the top 5%).
  Release-day first moves are larger than normal (median 39 bp vs 28 bp).
- That information is priced by 11:00. Following the signal after 11:00 loses (mean -12 bp, median ~0), and so does following the first move.
  Neither is significant, and neither beats the placebo. When the first move agrees with the signal, the median is +7.6 bp but the mean is negative.
  The tails go against it.
- Being long USO shares at 11:00 already has no edge, so a debit spread (same direction, paying spread and theta) cannot do better.

Verdict: refuted. There is no second move to continue. The only edge is the 10:30-11:00 reaction, which is too fast for options.
No ThetaData chains fetched.
