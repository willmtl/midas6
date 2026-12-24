# Noise-band momentum paper trade on real IBKR QQQ quotes: cost is not the problem, the tails are (2026-12-24)

Script: `engine/experiments/noise_band_paper.py` (run daily to extend; backfills from `--start`). Raw output: `noise_band_paper.txt`; every side: `noise_band_paper_sides.csv`.
Rule (paper rules, hourly checks, from `noise_band_explore.md`): band 1 sigma, 14-day lookback, checks 10:00..15:00 hourly, exit max(band, VWAP), fill at the next minute's open, flat at the close.
Quotes: IBKR 1-minute BID_ASK bars (time-average bid / ask) for the fill minute; a buy pays the ask, a sell the bid. The close exit is a market-on-close order, charged 0.
Data: IBKR read-only API, cached in `engine/.cache/ib1m/QQQ/`. Period 2026-06-01 .. 2026-12-24 (145 full days, half days skipped).

## Replication
IBKR bars vs the Polygon bars the backtest used, 127 overlap days: daily return correlation 1.000, sums 7.71% vs 7.71%, 0 days differing by > 5 bp. The live data matches the backtest.

## Real cost per side (150 intraday sides, 42 close exits)
- Half spread: median 0.22 bp, mean 0.26, p90 0.42.
- Fill at the ask/bid vs the 1m open the backtest fills at: median -0.07 bp, mean -0.11, p90 6.0 (the 1m open is a single trade print, so it scatters both ways).
- The backtest's 1 bp a side was too harsh. Break-even is 4.1 bp.

| 2026-06..12 | sum | Sharpe | without top 5 days |
|---|---|---|---|
| gross | 10.87% | 2.05 | -0.60% |
| real quotes | 11.04% | 2.08 | -0.49% |
| 1 bp a side (backtest) | 8.95% | 1.68 | -2.42% |

By month, real quotes: Jun +2.0, Jul -3.6, Aug +0.6, Sep +1.4, Oct +2.1, Nov +5.4, Dec +3.2 (%).

## Verdict: lead kept; cost question answered, tail question open.
At real quotes the cost is about a quarter of a basis point, so the rule keeps nearly all of its gross return. But without its 5 best days it is still slightly negative over these 7 months, as in the backtest.
Quote-based, not real fills: impact and queue are not measured, but at QQQ's depth a small market order fills at the touch.
Next: rerun monthly to extend the sample (live out-of-sample from 2026-12-24); adopt only if it stays positive without its top days.
