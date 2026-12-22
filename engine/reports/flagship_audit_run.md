# Flagship forward-score audit run · 2026-12-22

Works through `docs/flagship_audit.md` (9 items). Most of the scorer, ledger and trace fixes were already in 6e6cd06. This run verified them, fixed two remaining bugs and replayed the numbers.

## Method

- Production ledger: **none exists** on this host. There is no `forward_ledger.jsonl` or `forward_score.json`. `live_flagship_picks.json` was last written on 2026-10-29. Items 1b and 8 are therefore blocked.
- Stand-in: a replay of the deployed trace (`flagship_history.json`, copy dated 2026-12-21, 122 months from 2016-08 to 2026-11). Each month's book is frozen as `{date, exposure, picks[ticker, weight]}` and scored from `core_candle` daily closes up to 2026-12-11. The last month (2026-11-30 -> 2026-12-31) is partial. That is the known user-decision partial month, left as is.
- Series:
  - **old**: the 1544725 scorer (raw weights, no exposure, last close on or before the date, missing names = 0).
  - **norm_only**: the corrected scorer with exposure forced to 1.
  - **parity**: the corrected scorer, recorded 1 minute before the formation session's close, so entry = formation session or the next session for weekend month-ends.
  - **sched**: the corrected scorer, recorded at the `forward-ledger-monthly` time (day 1, 23:30 UTC), so entry = day-2 close.
  - **engine**: trace `basket_ret * exposure`.
- Provisional months (unresolved marks) are dropped from the compounded metrics below. The scorer itself returns `total = null`.
- Scripts: `engine/.cache/fa_replay.py`, `engine/.cache/fa_analyze.py` (gitignored scratch). Raw output: `engine/.cache/fa_replay.json`.

## Fixes made in this run

1. `backend/forward_score.py`: new `mark_day()`. TSX (`.TO`/`.V`) holdings were marked on NYSE sessions. On Canadian holidays (Canada Day, Civic Holiday, 3 Jan 2022) they had no exact close, so the whole compounded record went null. They now mark at the last XTSE session.
   - Replay provisional months, parity timing: 5 -> 2.
   - Replay provisional months, scheduled timing: 10 -> 3.
2. `backend/flagship_checks.py` `basket_risk`:
   - Picks with `weight=None` are dropped from the engine's basket return. They now no longer void the whole month.
   - TSX holidays now carry the last close for one session.
   - Synchronized MAE coverage: 106 -> 119 of 122 months.
3. `backend/test_forward_score.py`: added the audit's 4:1 / 0.5-exposure example (+3.5%) at three weight scales, a TSX-holiday mark case and a weight-None basket case. 10/10 tests pass in the container.

## Replay, full metric set (after fixes)

**FULL**

| series | n | total | CAGR | Sharpe | Sortino | Omega | maxDD | win | median | p5 | p95 | worst | best | total ex top-5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| old | 122 | -13983078383.9% | +nan% | 1.71 | 4.87 | 4.53 | -108.9% | 71% | +19.5% | -48.2% | +129.4% | -118.1% | +269.0% | -61410800.8% |
| norm_only | 120 | +38003.2% | +81.2% | 1.93 | 6.27 | 5.18 | -23.9% | 71% | +4.1% | -8.5% | +23.7% | -11.5% | +44.5% | +9132.4% |
| parity | 120 | +29514.3% | +76.7% | 1.94 | 6.79 | 5.56 | -20.8% | 71% | +3.9% | -8.1% | +22.8% | -9.0% | +44.5% | +7075.5% |
| sched | 119 | +22781.9% | +73.0% | 1.78 | 6.42 | 4.93 | -16.6% | 65% | +2.9% | -7.1% | +20.3% | -10.6% | +55.8% | +4952.6% |
| engine | 122 | +26993.9% | +73.5% | 1.92 | 6.96 | 5.43 | -18.6% | 70% | +2.7% | -6.2% | +21.5% | -9.0% | +44.5% | +6791.5% |
| SPY | 122 | +280.4% | +14.0% | 0.95 | 1.54 | 2.01 | -23.9% | 69% | +1.8% | -6.9% | +8.0% | -12.5% | +12.7% | +131.2% |

**IS 2020-23**

| series | n | total | CAGR | Sharpe | Sortino | Omega | maxDD | win | median | p5 | p95 | worst | best | total ex top-5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| old | 47 | +90949.5% | +469.6% | 1.63 | 5.09 | 4.13 | -92.5% | 66% | +19.7% | -44.7% | +128.5% | -72.6% | +269.0% | +760.6% |
| norm_only | 46 | +1054.4% | +89.3% | 1.84 | 6.78 | 4.99 | -20.9% | 67% | +3.7% | -8.2% | +24.9% | -8.8% | +44.5% | +224.1% |
| parity | 46 | +836.9% | +79.3% | 1.75 | 6.22 | 4.71 | -20.8% | 67% | +2.8% | -8.2% | +22.4% | -8.8% | +44.5% | +180.7% |
| sched | 46 | +827.6% | +78.8% | 1.64 | 6.04 | 4.28 | -16.6% | 61% | +4.8% | -7.3% | +20.0% | -10.1% | +55.8% | +169.6% |
| engine | 47 | +802.0% | +75.3% | 1.70 | 6.80 | 4.82 | -18.6% | 64% | +2.0% | -6.2% | +23.2% | -8.1% | +44.5% | +164.6% |
| SPY | 47 | +50.4% | +11.0% | 0.63 | 0.99 | 1.55 | -23.9% | 62% | +1.8% | -8.6% | +9.2% | -12.5% | +12.7% | -6.6% |

**OOS 2024+**

| series | n | total | CAGR | Sharpe | Sortino | Omega | maxDD | win | median | p5 | p95 | worst | best | total ex top-5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| old | 34 | -134198.7% | +nan% | 2.03 | 5.28 | 5.23 | -108.9% | 71% | +40.9% | -58.3% | +155.1% | -118.1% | +237.1% | -1440.4% |
| norm_only | 33 | +649.5% | +108.0% | 2.36 | 7.24 | 6.36 | -23.9% | 76% | +5.4% | -9.0% | +24.5% | -11.5% | +32.8% | +163.1% |
| parity | 33 | +656.4% | +108.7% | 2.48 | 9.13 | 8.01 | -16.6% | 76% | +5.1% | -7.0% | +24.5% | -9.0% | +32.8% | +165.5% |
| sched | 32 | +598.7% | +107.3% | 2.29 | 8.34 | 7.01 | -16.1% | 75% | +4.7% | -7.4% | +25.5% | -10.6% | +33.0% | +137.3% |
| engine | 34 | +639.2% | +102.6% | 2.43 | 8.73 | 6.98 | -12.2% | 71% | +6.6% | -6.9% | +19.5% | -9.0% | +33.9% | +178.4% |
| SPY | 34 | +59.7% | +18.0% | 1.48 | 3.35 | 3.02 | -7.8% | 65% | +1.8% | -3.9% | +6.1% | -4.9% | +10.5% | +15.9% |

**pre-2020**

| series | n | total | CAGR | Sharpe | Sortino | Omega | maxDD | win | median | p5 | p95 | worst | best | total ex top-5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| old | 41 | +11352.5% | +300.5% | 1.62 | 4.46 | 4.35 | -61.7% | 78% | +10.2% | -25.8% | +70.4% | -61.7% | +152.2% | +383.4% |
| norm_only | 41 | +340.4% | +54.3% | 1.71 | 4.80 | 4.43 | -13.7% | 71% | +1.8% | -8.5% | +20.1% | -9.6% | +26.2% | +77.5% |
| parity | 41 | +317.9% | +52.0% | 1.80 | 5.74 | 5.06 | -8.6% | 71% | +1.7% | -6.0% | +16.7% | -8.6% | +26.2% | +77.1% |
| sched | 41 | +253.1% | +44.7% | 1.63 | 5.40 | 4.34 | -8.3% | 61% | +1.8% | -4.9% | +13.8% | -8.2% | +27.4% | +60.4% |

Before the TSX fix, parity (117 scoreable months) was +32,234%, Sharpe 2.02, Omega 5.96, OOS Sharpe 2.75. Sched (112 months) was +16,077%, Sharpe 1.79. Those numbers were flattered or deflated by the months they dropped, which is why the holiday fix matters.

## Read

- **Item 1 (weights/exposure):** the old scorer is badly wrong.
  - Raw weight sums average 6.3 per book (median 7, max 15), so every month was magnified about 6x.
  - Median month +19.5% vs +3.9% corrected, worst -118% vs -9.0%, best +269% vs +44.5%.
  - Compounded equity went negative (maxDD -108.9%), which is meaningless.
  - Normalisation is almost the whole effect: per-month mean -24.7pp, max 235pp in 2020-06.
  - Exposure is the smaller effect: mean -0.27pp, max 12.7pp in 2021-01, a 0.5x pullback month.
- **Corrected forward score vs engine:**
  - Parity Sharpe 1.94 / Omega 5.56 vs engine 1.92 / 5.43.
  - IS 2020-23: 1.75 vs 1.70.
  - OOS 2024+: 2.48 vs 2.43.
  - The per-month basis gap has median 0.00pp. The largest gaps are weekend month-end entry shifts, e.g. 2024-11-30: engine buys the Fri 29 Nov close, forward buys Mon 2 Dec, and MVST +172% drives that month. The scorer reproduces the engine.
- **Big wins:** removing the top 5 months cuts parity from +29,514% to +7,076% (engine +26,994% -> +6,792%). The edge survives ex-top-5 in both halves: IS +181%, OOS +166%.
- **Item 3 (recording time):** freezing on day 1 at 23:30 UTC means entering at the day-2 close, about 1-2 sessions late. Cost by period:

| period | parity Sharpe | sched Sharpe | parity Omega | sched Omega | parity total | sched total |
|---|---:|---:|---:|---:|---:|---:|
| full | 1.94 | 1.78 | 5.56 | 4.93 | +29,514% | +22,782% |
| IS 2020-23 | 1.75 | 1.64 | 4.71 | 4.28 | +836.9% | +827.6% |
| OOS 2024+ | 2.48 | 2.29 | 8.01 | 7.01 | +656.4% | +598.7% |

  - Win rate falls from 71% to 65%. The worst month goes -9.0% -> -10.6%.
  - The entry effect has median -0.30pp per month and max 20.3pp (2017-08: 22.7% -> 2.4%).
  - Expect the live forward record to trail the backtest by about this much. That gap is a schedule effect, not decay.
- **Item 5 (missing marks):** 2 months stay unresolved:
  - 2022-08 MNDT (8.3% weight): Google cash takeout at $23, no settlement data.
  - 2026-06 TCNNF (12.5% weight): missing OTC bar.
  - The scheduled timing adds 2026-10 PSNL (5%, no 2026-12-02 bar).
  - So the corrected compounded total is null, as designed, until those are settled.
- **Item 6 (basket MAE):** loss from entry on synchronized daily marks vs the old weighted mean of per-name MAE:

| measure | median | p5 | worst |
|---|---:|---:|---:|
| old `basket_mae` | -5.4% | -15.2% | -28.5% |
| synchronized loss from entry, exposure 1 | -2.1% | -10.0% | -24.8% |
| synchronized loss from entry, with exposure | -2.1% | -8.9% | -24.8% |
| peak-to-trough drawdown | -5.9% | -14.7% | -28.3% |

  - Synchronization makes 91% of months shallower (median +2.1pp).
  - Peak drawdown is about as deep as the old number, so the old figure understated risk measured from the peak.
  - IS: worst loss from entry -24.8%, worst drawdown -28.3%. OOS: -16.8% and -22.6%.
  - Still unavailable: 2022-08, 2023-03, 2026-06.

## Per item

| # | item | status | result |
|---|---|---|---|
| 1a | normalise weights x exposure | done (6e6cd06, verified) | old scorer about 6.3x magnified; corrected matches the engine (Sharpe 1.94 vs 1.92) |
| 1b | preserve + recompute production periods | **blocked** | no production ledger exists; replay used instead; backup-on-overwrite in place |
| 2 | tests | done | 10/10; added the 3.5% example, scale invariance, TSX holiday, weight-None |
| 3 | recording time | done | entry = first close after recording; scheduled freeze costs Sharpe 0.16 full / 0.19 OOS |
| 4 | stale prices, delistings | **partly done, blocked** | exact marks; TSX holiday bug fixed. No verified settlement source for corporate actions (MNDT). TSX names score in CAD; the engine uses USD |
| 5 | missing observations | done | missing_weight / provisional / null totals verified; 2/122 months unresolved |
| 6 | portfolio drawdown | done + fixed | coverage 106 -> 119; loss from entry median -2.1% vs old -5.4%; drawdown reported separately |
| 7 | reconciliation | done (verified) | signature covers exposure/weight/conviction; freeze refuses a mismatch. Edge: a weight-None frozen pick would crash the scorer (0/122 months) |
| 8 | scheduling | **blocked** | beat schedules nothing by default; `forward-ledger-monthly` is not in ACTIVE_JOBS; no ledger has ever been written here. Operator decision; settings unchanged |

Not touched: the partial last month in `flagship_history.json` (user decision, flagged again in RESEARCH_LOG (45)).
