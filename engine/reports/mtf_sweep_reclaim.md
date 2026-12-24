# Multi-timeframe sweep-and-reclaim (Tom Vorwald video), 2026-12-24

Source: Tom Vorwald, "How to Find the Perfect Entry! (Multi-Timeframe Strategy)", YouTube 7vVlKQRJ4lE (DAX, discretionary).
Routine: mark daily support/resistance, refine on 30-minute (market profile), trade 5-minute structure at those levels:
a short spike below the level and back up = long; acceptance below = short to the next level.

Mechanical version (`engine/experiments/mtf_sweep_reclaim.py`, raw output `mtf_sweep_reclaim.txt`): QQQ / SPY 5-minute
bars 2017-2026, daily level = prior day's low / high, 1x, 1 bp a side, out at the close, entries before 15:00.
- reclaim PDL long: open above, trades below the prior low, first 5-minute close back above -> long.
- accept PDL short: first two consecutive 5-minute closes below the prior low -> short. Mirrors on the prior high.
- Top-down context: each split by prior close above / below its 50-day average.

## Result: refuted
| setup | QQQ <2021 | QQQ 2021+ | SPY <2021 | SPY 2021+ |
|---|---|---|---|---|
| reclaim PDL long | +1.4bp t+0.2 | -10.2bp t-2.0 | +1.1bp t+0.2 | -7.4bp t-2.2 |
| accept PDL short | -9.9bp t-1.5 | +1.1bp t+0.2 | -3.4bp t-0.7 | +3.2bp t+0.9 |
| reclaim PDH short | -5.8bp t-1.2 | -10.0bp t-2.1 | +1.4bp t+0.3 | -3.4bp t-0.8 |
| accept PDH long | -1.2bp t-0.3 | +7.3bp t+1.7 | -5.2bp t-1.2 | -0.8bp t-0.2 |

- The "spike and back" reclaim, the video's main entry, loses out of sample on both ETFs (t about -2): reclaims get
  sold again, not bought.
- Tails: mean without the 5 best trades is negative in every cell; no isolated big-win pocket.
- 50-day context split does not rescue anything in both halves (best: QQQ accept PDH long below 50d, 2021+ +12.9bp
  t+1.3, but only +3.8bp ex-top5, and <2021 +4.4bp t+0.4, -11.9bp ex-top5; n 58/123).
- Matches the 2026-12-15 prior-day high/low breakout test (intraday_reddit): prior-day levels carry no intraday edge
  on QQQ / SPY.

Not tested: the discretionary parts (market profile value areas, footprint, "P" profile shapes), DAX itself, 1-minute.
