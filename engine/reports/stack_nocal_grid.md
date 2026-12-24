# Stack without calendars: held-spread (a) and put-spread (m) sizes (2026-12-23)

The user: "ok we will try it without callendar". Same engine as `stack_cal_fill.py` (compounded, assignment, margin
interest, mid fills, 15:50 quotes), c0 = no D calendar. Script `engine/experiments/stack_nocal_grid.py`,
raw `engine/reports/stack_nocal_grid_raw.txt`, CSV `engine/.cache/stack_nocal_grid.csv` (read with `backend/stack_grid_read.py`).
Numbers are CAGR % / Sharpe / maxDD %. IS 2020-23, OOS 2024+. Need = peak measured need / equity; days>cap = share of days over cash.

| variant | all | IS | OOS | need | days>cap |
|---|---|---|---|---|---|
| c0 a1.0 m1 | 39.2/2.14/-9.3 | 42.8/2.29/-8.4 | 34.7/1.95/-9.3 | 1.16x | 25.2% |
| c0 a1.5 m1 | 43.3/2.14/-11.7 | 46.9/2.32/-8.7 | 38.6/1.91/-11.7 | 1.23x | 34.2% |
| c0 a1.0 m2 | 38.6/2.16/-8.4 | 43.5/2.31/-8.4 | 32.4/1.96/-7.3 | 1.16x | 25.2% |
| c0 a1.5 m2 | 42.7/2.20/-9.6 | 47.7/2.37/-8.1 | 36.4/1.96/-9.6 | 1.23x | 34.2% |
| c0 a2.0 m2 | 46.9/2.21/-11.8 | 52.1/2.42/-7.7 | 40.4/1.94/-11.8 | 1.31x | 34.7% |
| c0 a1.5 m3 | 41.4/1.93/-15.1 | 47.9/2.10/-15.1 | 33.5/1.70/-10.9 | 1.23x | 34.2% |
| c0 a2.0 m3 | 45.7/2.01/-14.9 | 52.3/2.19/-14.9 | 37.6/1.76/-13.5 | 1.31x | 34.7% |
| c3 a1.0 m1 VIX>13 (live) | 46.1/2.34/-10.9 | 48.5/2.48/-8.2 | 43.2/2.18/-10.9 | 1.16x | 25.2% |
| c6 a1.5 m2 VIX>13 | 57.1/2.46/-13.8 | 59.6/2.60/-11.9 | 53.8/2.29/-13.8 | 1.23x | 34.2% |

Findings
- Without calendars, OOS Sharpe is flat at 1.91-1.96 for every size up to m2; size moves CAGR and DD, not Sharpe.
  Best no-calendar cell: c0 a1.5 m2 (OOS 36.4/1.96/-9.6). a2.0 m2 adds +4 OOS CAGR for -2.2 DD.
- m3 hurts in both halves (OOS Sharpe 1.70-1.76, DD -11 to -15): don't go past m2.
- c0 vs live c3 at mid: OOS -6.8 CAGR, -0.22 Sharpe. At half-spread calendar fills, c3's OOS Sharpe is 1.97
  (`stack_cal_fill.md`), so c0 ties c3 if real calendar fills are about half spread, and loses if they are better.
- Not here: the -10%/-20% overnight-gap rows (this copy truncates before them). With no calendar the gap loss comes from the A and S spreads
  only, so it is not bigger than c3/c6 at the same a/m (spreads are defined risk).
