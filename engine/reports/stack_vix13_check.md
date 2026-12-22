
**Pre-live check of "calendars only when VIX > 13" (2026-12-22): the 2.5 does not survive main's bug fixes**
(`engine/experiments/stack_vix13_check.py`, raw table `engine/reports/stack_vix13_check.txt`, scored with
`backend/stack_grid_read.py engine/.cache/stack_vix13.csv`). User picked c6 a1.5 m2 VIX>13 (58.4/-12.0/2.53), asked to check
before going live: VIX>13 gate at the live sizes, and the gap / margin of the bigger legs.
- (Wrong, see next entry: the copied lines did not change.) Main's fix to `wheel_leads_combo.py` (called-away shares leave at d's close, expiry-day quotes from the raw chain, 3x size
  on a -1% open) added 2 lines; every stack script slices it by line (`L_[91:123]`) and crashed. Re-sliced to `L_[93:125]` in
  the 10 scripts. All stack grids from 2026-12-21 ran on the pre-fix file.
- Same reader, all-in 1x, all | IS | OOS | 2021+ Sharpe (CAGR / DD for all):

| variant | all CAGR / DD / Sharpe | IS | OOS | 2021+ |
|---|---|---|---|---|
| c3 a1 m1 cal all (live) | 36.4 / -11.2 / 2.01 | 2.24 | 1.73 | 1.81 |
| c3 a1 m1 cal VIX>13 | 37.3 / -10.1 / 2.07 | 2.31 | 1.76 | 1.89 |
| c4 a1 m2 cal VIX>13 | 39.1 / -19.4 / 2.08 | 2.26 | 1.83 | 1.85 |
| c5 a1.5 m2 cal VIX>13 | 44.0 / -20.7 / 2.13 | 2.34 | 1.85 | 1.88 |
| c6 a1.5 m2 cal VIX>13 | 46.4 / -22.1 / 2.16 | 2.35 | 1.91 | 1.90 |
| c6 a1.5 m2 cal all | 44.5 / -22.1 / 2.05 | 2.20 | 1.84 | 1.77 |
| pre-fix c6 a1.5 m2 VIX>13 (stack_gate2.csv) | 58.4 / -12.0 / 2.53 | 2.61 | 2.42 | 2.35 |

- The VIX>13 calendar gate still helps at every size (+0.06 to +0.11 Sharpe, DD same or better), live sizes included.
- The bigger legs no longer pay: m2 doubles the DD (-10 to -19/-22, IS) for +0.01 to +0.09 Sharpe. The whole stack lost
  ~0.3-0.4 Sharpe from the fix (live c3 a1 m1: 2.32 pre-fix, 2.01 now); which of the three fixes does it is not split out.
- Gap, 1.25x stack, worst day 2026-06-30: -20% gap costs -23.1% of equity at live sizes, -31.1% for c6 a1.5 m2;
  equity left 55.8% vs 28.1% maintenance (live), 44.3% vs 29.6% (c6 a1.5 m2). Peak need 1.16x vs 1.23x equity, days
  over the cash cap 16.4% vs 26.5%. shortcut: the gap charges 1% of equity per calendar.
Verdict: refuted for going live. Sharpe 2.5 from the stack alone is gone on fixed code (best 2.16). Keep the VIX>13 calendar
gate at the live sizes (2.01 to 2.07, DD -11.2 to -10.1); don't raise c / a / m.
