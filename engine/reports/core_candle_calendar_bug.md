# core_candle weekend-row bug: sweep, fixes, reruns (2026-12-24)

Found in `ey_explore.md`. Only one ticker has weekend rows in `core_candle`: BTC-USD (928 Sat/Sun rows since 2018).
Scripts that read every ticker and pivot by date get a calendar that includes weekends:
- month-end snapshots on a weekend hold 1 ticker, so the book is empty the next month;
- `pct_change(fill_method=None)` turns every Monday return into NaN, then 0;
- row-count windows (`% 5` weekly rebalance, `ffill(limit=60)`, `rolling(60)`) count weekend rows as days.

Fix (same idiom everywhere): right after the close pivot, `C = C[C.notna().sum(1) > 500]`, plus `.reindex(C.index)` on the volume pivot.

## Sweep: every script reading core_candle (backend/, engine/)
- Ticker-filtered (`ticker = '...'`, `ticker in (...)`): unaffected, no BTC.
- Already guarded with `C = C[C["SPY"].notna()]`: sharpe3_flow_fetch, sharpe3_flow, sharpe3_straddle_fetch, sharpe3_ivfetch, sharpe3_iv.
- Per-ticker aggregates, no calendar: swing_scanner (yearly dollar volume), serial_diluter_scan (last close), sharpe3_alt_fetch (top-500 list).
- **Affected, fixed:** sharpe3_factors.py (round 20, `_eq_factor.csv`), sharpe3_factors2.py (round 21, `_eq_factor2.csv`), sharpe3_alt.py (round 24, `_eq_alt.csv`). Also ey_explore.py (fixed earlier). sharpe3_ey_perfect.py runs the sharpe3_factors.py source, so the fix carries over.
- Not checked: buyback_explore* (owned by another agent).

All three CSVs were regenerated. The consumers (sharpe3.py, sharpe3_turbulence, sharpe3_round38, sharpe3_round39) were rerun before and after. Raw outputs: `core_candle_calendar_bug_raw/`.

## Old vs new (Sharpe; in-sample 2020-03..2022, out-of-sample 2023+, as the Sharpe-3 track splits)
| stream | old IS / OOS | new IS / OOS |
|---|---|---|
| earnings yield factor alone | 0.50 / 0.25 | 0.37 / -0.23 |
| gross profitability alone | 0.43 / 0.28 | 0.24 / 0.45 |
| momentum 12-1 alone | -0.17 / 0.18 | 0.42 / 0.22 |
| composite alone | 0.66 / 0.26 | 0.39 / 0.20 |
| reversal 5d weekly alone | 1.05 / 0.68 | 0.26 / -0.09 |
| earnings drift (SUE) alone | -0.66 / -1.61 | 0.31 / 0.28 |
| analyst surprise drift alone | -0.81 / -1.20 | 0.58 / 0.28 |
| p4 + .5 EY (p4 = 2.94 / 2.55, unchanged) | 3.06 / 2.64, without 10 best 2.23 | 3.01 / 2.60, without 10 best 2.19 |
| p4 + .5 EY + .5 reversal | 3.02 / 2.63 | 2.93 / 2.51 |
| **round 33 book: turbulence gate + .5 EY** | 3.22 / 2.88, without 10 best 2.47 | 3.17 / 2.82, without 10 best 2.41 |
| round 33 gate without EY (unchanged) | 3.09 / 2.78 | 3.09 / 2.78 |
| round 39 best (VXN-realized top x.5 + .5 EY) | 3.09 / 2.94, without 10 best 2.53 | 3.04 / 2.87, without 10 best 2.45 |

- Earnings yield now adds +0.08 IS / +0.04 OOS to the round-33 book (was +0.13 / +0.10). Every "+ .5 EY" row in rounds 33-39 falls by 0.04-0.07; the rankings within those rounds do not change.
- Round 20 IS pick changes: gross profitability at k .5 gives p4 OOS 2.64, earnings yield 2.60. Picking it on in-sample alone is not justified (IS 0.24 vs 0.37).
- SUE and analyst surprise drift flip from strongly negative to mildly positive. The old refutations rested partly on the bug. Neither helps p4 now: SUE IS-picked k .25 gives OOS 2.57 vs 2.55; analyst drift at k .5 gives 2.43.
- Reversal's old IS 1.05 was mostly the bug. Round 21's refutation stands, now more firmly.
- Small (0.01) changes in rounds 1-19 of sharpe3.py: rounding from today's DB candles, not the fix.

## Verdict
The bug inflated the earnings-yield overlay and reversal, and hid SUE and analyst drift. The live-candidate Sharpe-3 book (round 33/39 + .5 EY) loses about 0.06 OOS Sharpe and 0.06-0.08 without the 10 best days. It stays above the gate alone (2.78), so the overlay is weaker but not negative. That matches `ey_explore.md`: earnings yield is demoted, and FCF yield is the value lead.
