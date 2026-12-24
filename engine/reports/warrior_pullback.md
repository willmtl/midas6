# Ross Cameron (Warrior Trading) small-cap first pullback (2026-12-24)

Source: "Growing a $2k Account to $65,662.04 in 30 Days (My Day Trading Strategy)", YouTube xGIa8Vg0PWM.
Five pillars: up 10%+, price $2-20, relative volume 5x+, news, float under 20M shares. Entry: first pullback after
the opening surge, bought on the break of the prior candle's high, stop under the pullback low.

Script `engine/experiments/warrior_pullback.py`, raw `warrior_pullback.txt`, trades `warrior_pullback_trades.csv`.
- Universe: every US ticker that traded (Polygon grouped daily, delisted included), 2017-2026, split days dropped.
  27,747 candidate ticker-days (open 10%+ above prior close, open $2-20, day volume at least the 50-day average).
- 1-minute bars, entries 09:30-11:00: surge 5%+ above the open, pullback holding above half the move, buy stop 1 cent
  over the prior bar's high, stop 1 cent under the pullback low (risk at most 10%). First trigger only.
- Relative volume gate (known at entry): volume from 04:00 to entry at least one full average day.
  6,997 triggers, 4,371 pass the gate.
- Shares outstanding (Polygon ticker details on the date) stands in for float. News = Polygon news from the prior
  16:00 to entry; Polygon news barely covers small caps before 2021, so that pillar is 2021+ only.

## Result: refuted, loses before costs
| exit, gross | <2021 | 2021+ |
|---|---|---|
| 2R target / stop / 12:00 | -0.27% t-1.8 (n 1,177) | -0.34% t-3.9 (n 3,194) |
| same, entry minute never stopped (optimistic) | -0.28% | -0.21% t-2.2 |
| stop or the close | -1.11% t-3.9 | -0.66% t-2.2 |
| 2R, all 5 pillars (shares < 20M + news) | n 0 | -0.68% t-2.0 (n 297) |
| 2R, price $10-20 | +0.26% t+1.1 | -0.01% |

- Costs make it worse: at 10 bp a side, -0.47% / -0.54% per trade. Small-cap spreads are often 30 bp+.
- More pillars make it worse: low share count, news and gap 30%+ all lose more than the rest.
- Every year from 2018 on is negative (2017 +0.06%).
- Big wins (stop-or-close exit): the top 1% of trades sum to +43 pt of return, the rest -77 pt; 91% get stopped.
  The right tail is real (a few +500% runners) but doesn't pay for the stops. Without the 5 best, every split is negative.
- Trades that fail the relative-volume gate do better (~0%) than ones that pass it.
- Fits the earlier gap_news result (gap-ups of 20%+ lose 0.85% open to close) and orb_news (stocks-in-play ORB, net negative).

Not tested: premarket entries (Ross Cameron trades from 07:00), true float (no data), discretionary tape reading,
Level 2. His audited P&L is one trader's skill and selection, not a mechanical rule.
