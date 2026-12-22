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

## Before / after (not run)
| run | CAGR all | Sharpe all | Omega all | max DD | IS CAGR/Sharpe/Omega | OOS CAGR/Sharpe/Omega | D worst day 2023-12-27 |
|---|---|---|---|---|---|---|---|
| before | n/a | n/a | n/a | -11.22 (ttt_25) | n/a | n/a | -3.42 |
| after | not run | | | | | | |

- Reference stack (stack_iter_check, EOD path): 44.90 CAGR / 2.36 Sharpe / -10.98 DD.
- To produce the table, run
  `deck-stack exec backend -- timeout 1500 env PYTHONPATH=/app:/tmp/pydeps python -u -W ignore engine/experiments/qqq_strike_adjust_check.py`
  from a checkout whose `engine/.cache` holds the chains. It prints:
  - CAGR / Sharpe / Omega / max DD and q10/q50/q90/worst daily return for tot, D, A, H and wheel, split all / IS / OOS;
  - the D leg's worst days, before vs after;
  - the daily window 2023-12-15..2024-01-31.
  It saves `studies/ttt_stack_legs_{before,after}.parquet`. Then rerun `stack_iter_check.py` (EOD path, no QUOTE) for the
  44.90 / 2.36 / -10.98 reference.

## Status
- The backend container (`deck-stack exec`) mounts another checkout of the project (its RESEARCH_LOG runs to (75)), not this worktree. Its
  `engine/.cache` is empty, and `find /` in the container shows no chain parquet.
- This worktree has no `engine/.cache` either. ThetaData is off limits (no key, session held).
- The worktree guard rejects passing file contents to `deck-stack exec`. So no engine study and no repo test could run
  against this branch's code.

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
