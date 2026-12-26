# Market-wide short dynamics: short-interest change and daily short-volume ratio (2026-12-26)

Script `engine/experiments/market_short_interest_dynamics.py`; output `market_short_interest_dynamics.txt`, per-report series
`market_short_interest_dynamics_reports.csv`.

Signals (buy-only IWM / QQQ / SPY, buy next open, hold 20 sessions, no overlap, 2 bp a side; dip = ETF 20-session return below its
in-sample 33rd percentile; cuts from in-sample < 2024; placebo = 300 circular shifts of the extra condition, dip kept fixed):
1. change in cap-weighted % shorted over 1 / 2 FINRA reports (same names, same price and share count), 2018-2026, 215 reports
2. FINRA daily short-sale volume ratio (off-exchange short volume / total, all symbols), z over 252 sessions, and its 5-day mean,
   2009-08..2026-12 (CNMS files since 2018-08, per-venue sum before; overlap 2018-08..10 corr 1.000, mean diff 0.000 pp).
   Day d's file is out that evening; entry is d+1 open (no lookahead).

## Short-interest change: nothing
Shorts covering fast after a dip: IWM +0.86 (placebo 62%), QQQ +0.58 (63%), SPY +1.40 (70%), no better than the dip alone. Shorts
building fast over 2 reports: SPY +2.40 alone (placebo 6.0%), QQQ dip + building +2.61 (10.7%, out-of-sample +0.25). Not significant
across 12 tests. Latest (2026-12-10): 2.01% of cap shorted, +2.9% over 1 report (building).

## Daily short-volume ratio: dip + LOW ratio is a lead

| ETF | dip alone | dip + ratio z < IS 20th | ex-top-5% | win | IS (n) | OOS (n) | placebo |
|---|---|---|---|---|---|---|---|
| IWM | +0.89 (111) | **+2.93 (49)** | +2.74 | 71% | +3.03 (39) | +2.86 (10) | 0.7% |
| QQQ | +1.40 (116) | **+2.98 (54)** | +2.76 | 72% | +3.04 (43) | +1.98 (11) | 3.3% |
| SPY | +1.52 (119) | **+2.74 (48)** | +2.65 | 77% | +3.08 (38) | +2.48 (10) | 1.3% |

- 5-day mean version agrees: IWM +3.09 (placebo 1.7%), SPY +2.90 (1.3%), QQQ +2.51 (17%).
- High ratio + dip is no better than the dip alone (placebo 27-96%); the ratio alone (no dip) does nothing (quintile rank corr ~0).
- Reading: in a dip, sellers that are not short sellers (real long liquidation, low off-exchange short volume) mark a better bottom
  than a dip driven by shorting / market-maker short sales.
- n about 50 per ETF since 2010 (vs 13-16 for borrow stress), out-of-sample n 10-11. The three ETFs are correlated, so this is
  one finding, not three; 12 dip tests were run, so the 0.7-3.3% placebos are moderate, not decisive.
- Caveat: FINRA short volume counts only off-exchange trades and includes market-maker short sales (biased up, median 45%).

## Verdict
Short-interest change: no use. Dip + low daily short-volume ratio: new lead, same shape as dip + borrow stress, with 4x the trades.
Next: overlap with borrow stress, and as a gate / sizing on the main strategy (see things_to_try).
