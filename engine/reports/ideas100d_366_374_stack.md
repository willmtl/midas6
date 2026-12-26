# Ideas 366-374: stack option legs inside the main strategy (2026-12-27)

Source: `engine/reports/new_ideas_2026-12-27.md` section 5. Frame: the main strategy (unlevered idle-capital-to-stack mix,
overlays x0.5 after VIX/VIX3M > 1.05), baseline 60.3 / 2.66 / -12.4 (IS 2020-23 70.5 / 2.93, OOS 2024+ 48.1 / 2.29, without the
top 10 days 49.9 / 2.39). No margin, no shorting, 15:50 fills from `chain_1550`, strikes by delta.

Method: the live stack (QQQ wheel + held-shares put spread + monthly 2/8% put spread with 4x take profit + 3x weekly double
calendar) was rerun once with extra rows (`n366_374_stack.py`, rows built in `n366_374_inj.py`), each row swapped into the main
(same swap as ideas100c: logged stack + capital curve x (row return - logged stack return)), no refit. The rerun 4x row equals
the logged stack row exactly (max daily diff 0), so the rerun main is the baseline to the decimal. 372 changes the shares-leg
slot cap (`sh.py` harness). Re-centre and Wednesday calendars use an own daily-mark calendar (mid marks, short legs settled at
intrinsic, $0.65 a contract a leg); its hold version tracks the live calendar to $220 max over 2020-26 (end $60,552 vs
$60,347), and only the difference (re-centre - own hold) or the Wednesday half is added to the live calendar.

Scripts `engine/experiments/ideas100d/n366_374_stack.py`, `n366_374_inj.py`, judge `n366_374.py`; raw output
`engine/reports/ideas100d_out/n366_374_raw.txt`; stack rows `engine/.cache/studies/n100d_stack_base*.csv`.

## Results (deltas IS / OOS / without top 10 days, CAGR / Sharpe, vs baseline)

| idea | rule | changed | main CAGR / Sharpe / DD | deltas | diff without own 10 best days | verdict |
|---|---|---|---|---|---|---|
| 366 | drop the monthly 2/8% put spread | 352 weeks | 59.0 / 2.38 / -14.2 | -1.6/-0.28, -0.9/-0.29, -1.8/-0.30 | -14.0% | killed: the spread is not drag inside the main; 2022 -16.4% without it, drawdown -12.4 -> -14.2 |
| 367 | drop the held-shares put spread | 340 weeks | 56.2 / 2.71 / -9.3 | -3.4/+0.04, -5.0/+0.05, -3.6/+0.04 | -34.0% | killed (CAGR -3 to -5 everywhere; Sharpe +0.04 and DD -9.3 only because the leg carries risk and return); stack alone 31.7 / 1.79 / -9.8 vs 37.0 / 1.75 / -16.4 |
| 368 | re-centre the double calendar when QQQ passes a strike (close and reopen 0.15 delta, same back expiry, natural fills) | 69 re-centres (15/6/7/11/13/5/12 by year), median cost 0.08% of equity | 57.3 / 2.54 / -13.4 | -4.1/-0.18, -1.8/-0.04, -2.8/-0.13 | -23.9% | killed vs the hold control (5 of 7 years negative) |
| 369 | split the 3x calendar into 1.5x Friday + 1.5x Wednesday from 2023 (first year with >= 45 Wednesday cycles) | 205 weeks | 59.9 / 2.67 / -12.4 | +0.3/+0.01, -1.2/-0.01, -0.4/+0.00 | -7.1% | killed (2025 -1.9, 2026 -1.9) |
| 370 | calendar 3x -> 2x after 2 losing weeks, back after a winning week (neighbours 1 / 3 weeks) | 34 weeks (42 at 2x) | 60.2 / 2.66 / -12.4 | -0.0/-0.00, -0.3/-0.01, -0.2/-0.01 | -2.0% | killed; 1 week: -0.1/+0.00, -0.9/-0.02, -0.5/-0.01; 3 weeks: flat (7 weeks changed) |
| 371 | put spread take profit 3x / 5x / 6x vs live 4x | 49 / 22 / 23 weeks | 58.8 / 2.57; 59.7 / 2.64; 59.2 / 2.63 | 3x -4.1/-0.17, +1.5/+0.01, -1.6/-0.10; 5x -0.8/-0.02, -0.5/-0.01, -0.6/-0.02; 6x -0.7/-0.01, -1.6/-0.06, -1.1/-0.04 | -15.3 / -8.3 / -11.2% | killed: 4x stays best inside the main (neither neighbour beats it) |
| 372 | 15 shares-leg slots while the wheel holds assigned QQQ (prior day), 20 otherwise (17 / 12 neighbours) | 10 trades dropped (6 / 13) | 59.7 / 2.63 / -12.4 | -0.9/-0.06, -0.4/+0.00, -0.7/-0.03 (vs rebuilt shares base -0.2/-0.01, -0.4/-0.01, -0.2/-0.01) | -10.8% | killed; without 2020 and 2022 -0.9% (2025 -0.9) |
| 373 | calendar 1.5x on cycles opened while VIX/VIX3M > 1.05 (prior close); 1.25x / 2x neighbours | 6 cycles | 60.5 / 2.67 / -12.4 | +0.2/+0.01, +0.2/+0.01, +0.2/+0.01 (1.25x +0.1 each, 2x +0.4/+0.01..+0.02) | -0.3% (2x -0.6%) | FRAGILE: passes all three splits with agreeing neighbours, but only 6 gate cycles (2020 and 2025), the gain is gone without its best days; paper only |
| 374 | assigned-shares 0.50-delta call at ~10 DTE instead of the nearest (~7 DTE) | 25 calls vs 29 live, 324 weeks changed (path-dependent wheel) | 55.5 / 2.51 / -11.9 | -7.3/-0.23, -1.9/-0.03, -4.4/-0.16 | -36.2% | killed (2021 -10.8, 2022 -5.8). ~14 DTE (28 calls, 119 puts vs 153): 59.9 / 2.44 / -12.5, +4.4/-0.05, -5.6/-0.47, -0.9/-0.23, w/o own 10 best days -31.3%, worst week -7.9%, 2026 -11.8: killed |

Notes
- The stack-alone table (all-in, compounded, assignment, margin interest) is in the raw file; dropping the held-shares spread
  cuts the stack's need from 1.15x to 1.01x of equity, but the main already stays under 100% gross with it.
- 373 adds calendar debit only on 6 cycles (0.5% of equity extra at 1.5x); peak gross stays under 100% since the gate already
  halves the overlays.
- 369: Wednesday weeklies in the cached chain from 2021 (37 cycles), >= 45 a year only in 2023; 2024-25 have 35.

## Positives

None. 373 (calendar 1.5x on gate cycles) is flagged fragile (6 episodes) in `docs/ideas100_positive.md`.
