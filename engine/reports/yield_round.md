# Round dividend-yield support: refuted (2026-12-24)

Idea: a payer at 2.5% trailing yield drops until it yields 3%; income buyers watching round yields step in, so the
drop stops there.

Script: `engine/experiments/yield_round.py` (cached data only). Events: `engine/.cache/yield_round_events.parquet`.

## Setup
- Universe: every ticker with cached dividends + daily bars (742 tickers with events, delisted included), 2004-2026.
- Trailing 12-month yield = dividends with ex-date in the last 365 days (moved to the split-adjusted basis) / split-adjusted
  close. Needs >= 4 payouts in 400 days, yield 1-12%.
- Event: yield crosses a level L from below on a down day, with the dividend sum unchanged (so price did it), and the
  yield stayed under L for the prior 20 sessions. L on a 0.1% grid from 1.0 to 11.9.
- Groups: whole (3.0%, 4.0%...), half (2.5%, 3.5%...), other (every other 0.1% step). Same mechanism, only the
  roundness differs; "other" is the control.
- Entry next open (the yield needs today's close), exit close of day +h; excess over SPY on the same timing.
- IS 2004-2015, OOS 2016-2026. 65,297 events.

## Results (excess over SPY, %)
| horizon | period | whole n | whole median | whole hit | other median | other hit | half median |
|---|---|---|---|---|---|---|---|
| 1d | IS | 1,714 | 0.03 | 50.5 | 0.03 | 50.9 | 0.07 |
| 1d | OOS | 4,961 | -0.10 | 47.1 | -0.06 | 48.3 | -0.07 |
| 5d | IS | 1,714 | 0.18 | 52.3 | 0.21 | 52.7 | 0.45 |
| 10d | IS | 1,714 | 0.32 | 52.5 | 0.31 | 52.9 | 0.35 |
| 20d | IS | 1,714 | 0.20 | 51.3 | 0.31 | 51.7 | 0.46 |
| 20d | OOS | 4,961 | -0.54 | 47.1 | | | -0.66 |

- Tails: 10th/90th percentiles match across groups at every horizon (10d IS whole -8.2/+10.2, other -8.0/+10.6), so no
  group hides a tail.
- By level (10d median, OOS): every whole level from 2% to 11% is negative (-0.03% to -0.99%); IS mixed sign.
- By year, 10d whole-minus-other median: 23 years, 11 positive, 12 negative, all within +-0.7pp except 2004 (-1.85).
- By yield bucket, 20d share positive: whole 46-49%, other 46-49%.

## Verdict
Refuted. Round yields get no buying the other 0.1% levels don't get; whole levels are, if anything, a hair worse
than the control. Price-driven yield crossings themselves lag SPY OOS (median about -0.5% over 20 days), so "the yield
got high, buy it" is a falling-knife signal on its own, not support.

Limits: trailing yield only (screeners also show forward yield, which changes on dividend announcements, not tested);
daily closes only (an intraday touch-and-bounce at the level is not measured); special dividends counted in the
trailing sum.
