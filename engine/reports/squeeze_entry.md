# Short-squeeze entry, two stages: refuted

**Verdict: refuted.** The watchlist plus a confirmed start, buying shares with a stop, loses money out of sample. The typical trade hits the stop, at -8.5%. The squeeze score does filter: every watchlist beats the same trigger on all high-short-interest names. But no watchlist, trigger or exit makes the median trade positive, IS or OOS.

Script: `engine/experiments/squeeze_entry.py`. Raw output: `squeeze_entry.txt`; grid: `squeeze_entry_grid.csv`; best-config trades: `squeeze_entry_rows.csv`. Prior study: [short_squeeze_warn](short_squeeze_warn.md) (log 187).

## Setup
- **Watchlist** (`squeeze_score`, fit on IS 2020-23): names ranked top 5, 10 or 20, or scoring above the IS top-0.5% or top-2% cut, on any of the 5 or 10 sessions before the trigger.
- **Trigger**:
  - day return ≥ 5, 10 or 15%;
  - volume ≥ 2, 3 or 5× the 20-session median;
  - close in the top 50% or 25% of the day's range;
  - optional gap up;
  - close ≥ $1 and 20-session dollar volume ≥ $1M;
  - at most one trigger per name per 10 sessions.
- **Entry**: next open, or the trigger-day close (a stand-in for 15:50).
- **Exits**:
  - fixed stop at -8, -12 or -20% (filled at the open when the price gaps through it);
  - trailing stop of 15 or 25%;
  - target of +30 or +50%;
  - time stop after 5, 10 or 20 sessions.
- **Costs**: 0.5% round trip (1.5% below $5).
- **Grid**: 52,650 configurations. Each was ranked on IS by its mean return after dropping the top 5% of trades.

## Best IS configuration
Top-5 watchlist within 10 sessions; trigger +5% day, 5× volume, close in the top 25% of the range; entry at the close; -8% stop, 25% trailing stop, +30% target, 10-session time stop.

| | n | /month | median | win | mean ex-top-5% | worst | best |
|---|---|---|---|---|---|---|---|
| IS 2020-23 | 51 | 1.0 | -7.9% | 47% | +5.2% | -17.4% | +61.8% |
| OOS 2024+ | 31 | 1.0 | -8.5% | 16% | -3.7% | -12.9% | +29.5% |

The same trigger and exits with each watchlist, and with the two no-watchlist baselines (OOS):

| watchlist | n | median | win | mean ex-top-5% |
|---|---|---|---|---|
| top 5 | 31 | -8.5% | 16% | -3.7% |
| top 10 | 50 | -8.5% | 20% | -2.7% |
| top 20 | 78 | -8.5% | 29% | -0.6% |
| top 0.5% | 28 | -8.7% | 14% | -4.4% |
| top 2% | 58 | -8.5% | 28% | +0.5% |
| every high-short-interest name (no watchlist) | 673 | -6.8% | 37% | -1.5% |
| every name (no watchlist) | 1568 | -8.5% | 34% | -2.1% |

Robustness of the grid:
- Of the 200 best IS configurations:
  - 24% have a positive OOS mean ex-top-5%;
  - 2% have a positive OOS median;
  - the median across them is -8.5% (OOS median trade) and -2.1% (OOS mean ex-top-5%).
- Across all configurations, IS only:
  - 7% have a positive mean ex-top-5%;
  - 1% have a positive median.

Big events: the rule caught GME on 2021-01-21 (+29%, capped by the target) and BBBY on 2022-08-05 (+33%). It never triggered on AMC in May 2021. Any IS edge rests on a few winners above +30%. Most trades are stop-outs.

For scale, the 4%-day swing sleeve (pullback10, gross): IS median +15.4% (84% win, n 116); OOS median +14.5% (82% win, n 44).

## Limits
- Daily bars only:
  - stop and target fills are approximate (stop checked first);
  - trading halts are ignored;
  - the trigger-day close stands in for 15:50.
- No borrow-fee history or float. Short interest is measured against shares outstanding.
- For IS dates the score is in-sample.
- No intraday 5-minute entry. The daily version gives no reason to fetch intraday data.

## Live
`squeeze_entries(date)` returns the triggers of the IS-best configuration for monitoring only. Do not trade it.
