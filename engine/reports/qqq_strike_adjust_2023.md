# qqq_strike_adjust_2023

QQQ strikes in the cached EOD chains shift by -0.22 from 2023-12-27 (400.00 -> 399.78, 185 -> 184.78). Code that marks held
legs by exact (strike, expiration) loses them across the change. Fixed once in `engine/backtest.py` (`Ticker`); the
before/after rerun is **not done**: no cached chains were reachable from this session (see "Status").

## Observation (from the caller's scan of `engine/.cache/chain_eod/QQQ/<year>.parquet`)
- Off-grid strikes (not on the $0.50 grid): 2023 only on 12-27..12-29; 2024 11.5% of rows; 2025 2.2%; 2026 1.2%. The offset
  is always -0.22. SPY is clean.
- Reading: these are OCC-adjusted series. Contracts listed before 2023-12-27 keep trading with the strike cut by 0.22 next to
  newly listed standard strikes. The 2025/2026 share fits that: long-dated expirations listed before the change (LEAPS,
  quarterlies) enter the DTE <= 60 window later. The cause (which corporate action) is not checked here.
- Not confirmed yet: whether standard and adjusted strikes coexist for the same (date, expiration).
  `engine/experiments/qqq_strike_adjust_check.py` part 1 prints this. Expected: early on, near expirations list only the
  adjusted K-0.22 for the old strikes (which is why the leg is lost), and later old expirations list both.

## Root cause (confirmed in the code)
- `Ticker.quote(day, right, strike, exp)` matches the strike exactly. A contract opened at K before 12-27 has no K row from
  12-27 on, only K-0.22, so `quote` returns None.
- Weekly double calendar (`wheel_ideas_batch6.dcal_weeks`, rebuilt in `_stack_iter_helpers.calendar`): the exit price of
  the ~30 DTE long leg is `t.quote(x, side, K, lo.expiration)`. When that is None, the helper's patch prices the leg at
  intrinsic `max(sg*(S1-K),0)`, so all of the long leg's time value is lost on the exit day. Daily marks in `calendar()`
  stay at the last mark. This gives the -3.42% D-leg day on 2023-12-27 (QQQ +0.15%), inside the stack's worst drawdown
  (-11.22%, trough 2024-01-04).
- The same miss hits any held QQQ contract marked through `Ticker.quote`: the wheel's short puts/calls (`Backtest`), the A
  and H put spreads (`spread()`), and buybacks and take-profits.
- `Ticker.surface` also offered the adjusted series (399.78 etc.) for new trades.

## Fix (`engine/backtest.py`)
- `STRIKE_ADJ = {"QQQ": (2023-12-27, -0.22)}` plus `split_adjusted(tk, ch)`. On or after that day, rows that are off the
  $0.50 grid and land on it once 0.22 is added back are moved out of `self.chain` into `self.adj`. There they are keyed by
  the original strike.
- `quote()`: tries the exact standard match first, then falls back to `self.adj[day]`. A contract held across the change
  is marked from its adjusted series. New trades (`surface`, `pick`, `legs`) see only standard strikes.
- Test: `engine/tests/test_backtest.py::StrikeAdjustTest`. The repo's test runner could not be run (see Status). The same
  logic was checked inside the backend container with an inline copy: 400 held from 12-26 is quoted from the 399.78 row
  on 12-27, 401 from its own row, SPY is untouched.
- Residuals, not fixed:
  1. When both series exist, exact-first marks an old held K from the new standard K. That is off by about 0.22 x delta a
     share; it is right for positions opened after the change.
  2. Expiry intrinsic in callers uses K, not K-0.22: `spread()` line 12, `dcal_weeks` `intr`, and `Backtest` settlement.
     That is at most $0.22 a share on adjusted contracts that expire ITM.
  3. Scripts that read `data.chain_eod` directly are not covered. See the list below.

## Status
- Measured from this worktree (chains in `engine/.cache`): `cp studies/ttt_stack_legs.parquet ttt_stack_legs_before_adj.parquet`, rebuild with
  `ttt_stack_legs.py`, then `qqq_strike_adjust_compare.py` (table below). First version still lost the 2023-12-27 D day: `quote()`
  returned None when the day had no standard rows (12-27/28 every QQQ row is adjusted); fixed by falling back to the adjusted rows then.
- Result: D leg 2023-12-27 -3.42% -> +0.09%; stack total all 45.28/2.31/1.62 -> 46.17/2.34/1.63, IS 47.21 -> 48.61, OOS 43.04 -> 43.29,
  max DD -11.22 -> -10.95. The gain sits in IS (one day plus the following week); OOS barely moves. Live rule unchanged.


## Likely affected (multi-day QQQ option positions marked by exact strike across 2023-12-27+; not rerun)
- Via `Ticker.quote` (fixed by this change once rerun):
  - The live-stack family: `stack_realism.py`, `stack_realism_ad.py`, `stack_iter_go.py`, `stack_iter_check.py`,
    `stack_dcal3_protect.py`, `stack_dcal_size.py`, `stack_put_spread_{grid,delta,restrike}.py`, `stack_ma50_switch.py`,
    `stack_new_techniques.py`, `stack_ad_{cheap_put,crash_otm,crash_schedule,crash_selective}.py`, `stack_long_call.py`.
  - What the stack family builds on: `wheel_stack_late.py`, `wheel_ideas_batch6.py` (dcal_weeks / dcal_ret).
  - The stack legs and the studies that read them: `ttt_stack_legs.py`, `ttt_25_dd_attribution.py`,
    `ttt_54_delayed_liquidation.py`, `ttt_58_withdrawals.py`.
  - Other `Ticker.quote` users: `dcal_keep.py`, `qqq_put_take50.py`, `qqq_strangle_managed.py`, `ratio_lizard.py`,
    `weekend_theta.py`, `panic_putwrite.py`, `wheel.py`, `wheel_since.py`, `wheel_itm_call.py`, `wheel_b4_condor_gap.py`,
    `wheel_ideas_batch*.py`, `wheel_ten2_flow.py`, `wheel_vix_hedge.py`, `wheel_vix_regime.py`, `flagship_wiki.py`, and
    every QQQ `Backtest` wheel (the live wheel included).
- Via raw `data.chain_eod` / `_chain_common.chain()` with exact-strike joins (NOT fixed by this change):
  - `ttt_22_assignment_recovery.py` (MID indexed by date/exp/strike), `ttt_52_dcal_substitution.py`, `ttt_53_intrinsic_marks.py`;
  - `flyagonal.py`, `straddle.py`, `event_straddles.py`, `hivol_putwrite.py`, `hivol_strangle.py`, `mispricing.py`,
    `swing_wheel/stack_put_hedge.py`, `wheel_earn_hedge.py`, `xnd_xsp.py`, `wheel_ten2_options.py` (reads `t.chain` directly).
  - These also see the adjusted rows as tradable strikes.
- Single-session studies are unaffected: same-day surface, IV and skew snapshots (ttt_19/20/41/63/65/66/67). The exception
  is the off-grid rows entering their strike sets, which is a small effect.

## Measured before / after (stack legs, 16:15 EOD path)

| leg | period | run | CAGR | Sharpe | Omega | maxDD | q10 | q50 | q90 | worst |
|---|---|---|---|---|---|---|---|---|---|---|
| tot | all | before | 45.28 | 2.31 | 1.62 | -11.22 | -0.736 | 0.077 | 1.207 | -6.62 |
| tot | all | after | 46.17 | 2.34 | 1.63 | -10.95 | -0.752 | 0.081 | 1.227 | -6.68 |
| tot | IS 2020-23 | before | 47.21 | 2.40 | 1.66 | -8.24 | -0.700 | 0.085 | 1.179 | -4.34 |
| tot | IS 2020-23 | after | 48.61 | 2.47 | 1.69 | -8.24 | -0.687 | 0.086 | 1.179 | -4.34 |
| tot | OOS 2024+ | before | 43.04 | 2.19 | 1.56 | -9.35 | -0.808 | 0.073 | 1.273 | -6.62 |
| tot | OOS 2024+ | after | 43.29 | 2.17 | 1.56 | -10.95 | -0.826 | 0.077 | 1.299 | -6.68 |
| wheel | all | before | 31.43 | 1.77 | 1.55 | -10.48 | -0.730 | 0.017 | 1.024 | -5.86 |
| wheel | all | after | 31.43 | 1.77 | 1.55 | -10.48 | -0.731 | 0.017 | 1.024 | -5.86 |
| wheel | IS 2020-23 | before | 33.59 | 1.83 | 1.61 | -10.48 | -0.667 | 0.018 | 0.992 | -4.90 |
| wheel | IS 2020-23 | after | 33.59 | 1.83 | 1.61 | -10.48 | -0.667 | 0.018 | 0.992 | -4.90 |
| wheel | OOS 2024+ | before | 28.83 | 1.68 | 1.48 | -9.42 | -0.802 | 0.017 | 1.059 | -5.86 |
| wheel | OOS 2024+ | after | 28.82 | 1.68 | 1.48 | -9.48 | -0.802 | 0.017 | 1.060 | -5.86 |
| A | all | before | 6.43 | 1.66 | 1.63 | -5.99 | -0.080 | 0.002 | 0.188 | -1.80 |
| A | all | after | 6.73 | 1.73 | 1.65 | -5.79 | -0.083 | 0.002 | 0.192 | -1.82 |
| A | IS 2020-23 | before | 6.16 | 1.92 | 1.88 | -1.92 | -0.037 | 0.002 | 0.124 | -1.56 |
| A | IS 2020-23 | after | 6.15 | 1.92 | 1.88 | -1.92 | -0.037 | 0.002 | 0.124 | -1.56 |
| A | OOS 2024+ | before | 6.82 | 1.49 | 1.48 | -5.74 | -0.139 | 0.003 | 0.252 | -1.80 |
| A | OOS 2024+ | after | 7.50 | 1.62 | 1.52 | -5.79 | -0.137 | 0.003 | 0.263 | -1.82 |
| D | all | before | 4.76 | 1.09 | 1.30 | -6.94 | -0.201 | 0.000 | 0.261 | -3.42 |
| D | all | after | 5.17 | 1.23 | 1.32 | -6.12 | -0.203 | 0.000 | 0.258 | -1.63 |
| D | IS 2020-23 | before | 3.07 | 0.74 | 1.19 | -6.12 | -0.201 | 0.000 | 0.257 | -3.42 |
| D | IS 2020-23 | after | 4.08 | 1.06 | 1.26 | -6.12 | -0.199 | 0.000 | 0.257 | -1.12 |
| D | OOS 2024+ | before | 6.99 | 1.52 | 1.44 | -3.85 | -0.200 | 0.000 | 0.262 | -1.63 |
| D | OOS 2024+ | after | 6.62 | 1.42 | 1.40 | -3.85 | -0.206 | 0.000 | 0.255 | -1.63 |
| H | all | before | -0.63 | -0.06 | 0.99 | -16.17 | -0.428 | -0.036 | 0.487 | -2.51 |
| H | all | after | -0.74 | -0.07 | 0.99 | -16.66 | -0.428 | -0.036 | 0.484 | -2.51 |
| H | IS 2020-23 | before | 0.32 | 0.08 | 1.01 | -16.17 | -0.450 | -0.031 | 0.501 | -2.02 |
| H | IS 2020-23 | after | 0.30 | 0.08 | 1.01 | -16.17 | -0.450 | -0.032 | 0.501 | -2.02 |
| H | OOS 2024+ | before | -1.84 | -0.23 | 0.95 | -14.07 | -0.395 | -0.040 | 0.476 | -2.51 |
| H | OOS 2024+ | after | -2.08 | -0.26 | 0.95 | -14.08 | -0.395 | -0.040 | 0.475 | -2.51 |

sessions changed (|diff| > 1e-6): 681, all before 2023-12-27: 0
D leg worst 5 days before: 2023-12-27 -3.42%, 2025-04-04 -1.63%, 2026-06-05 -1.22%, 2026-11-05 -1.21%, 2023-09-21 -1.12%
D leg worst 5 days after:  2025-04-04 -1.63%, 2026-06-05 -1.22%, 2026-11-05 -1.21%, 2023-09-21 -1.12%, 2022-01-07 -0.93%
tot 2023-12-20..2024-01-10 before/after (%):
            before  after  D before  D after
2023-12-20   -1.91  -1.91     -0.53    -0.53
2023-12-21    1.53   1.53      0.35     0.35
2023-12-22    0.25   0.25      0.10     0.10
2023-12-26    0.59   0.59      0.04     0.04
2023-12-27   -3.25   0.20     -3.42     0.09
2023-12-28   -0.06  -0.07      0.00     0.00
2023-12-29   -0.61  -0.48     -0.14     0.00
2024-01-02   -3.09  -2.71     -0.59    -0.50
2024-01-03   -3.00  -2.28     -0.87    -0.49
2024-01-04   -1.72  -1.51      0.00    -0.40
2024-01-05    0.00   0.33      0.00    -0.14
2024-01-08    1.85   1.69      0.00    -0.01
2024-01-09    0.16   0.20      0.00    -0.02
2024-01-10    0.63   0.54      0.00    -0.16

