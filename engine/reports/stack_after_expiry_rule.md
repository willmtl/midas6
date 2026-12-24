
**Expiry-day roll rule adopted (user, 2026-12-22): the stack is back to Sharpe ~2.5** (supersedes "Not adopted" above).
User: "letts put expires and wait the next day to sell a new put is fine". A put whose roll buy-back would land on its
expiry day is left to expire: `engine/experiments/wheel.py` roll condition, `engine/live/wheel_live.py` (buy-back only when
`exp > today`; on expiry day it waits for settlement and sells the next session). Re-ran on the new wheel
(`wheel_expiry_roll.py`, `stack_sharpe_grid`, `stack_gate_grid2`, `stack_vix13_check.py`; reader `backend/stack_grid_read.py`):

| variant | all CAGR / DD / Sharpe | IS | OOS | 2021+ |
|---|---|---|---|---|
| wheel alone | 31.5 / -10.5 / 1.77 | 1.83 | 1.68 | 1.69 |
| c3 a1 m1 cal all (live) | 45.4 / -11.2 / 2.31 | | | |
| c3 a1 m1 cal VIX>13 | 46.3 / -9.2 / 2.37 | 2.48 | 2.23 | 2.25 |
| c5 a1.5 m2 cal VIX>13 | 55.2 / -11.2 / 2.49 | 2.60 | 2.35 | 2.32 |
| c6 a1.5 m2 cal VIX>13 | 57.8 / -12.0 / 2.51 | 2.61 | 2.39 | 2.33 |
| c6 a1.5 m2 cal all | 55.7 / -17.1 / 2.40 | | 2.32 | |
| c6 a1.5 cal VIX>15 (gate2) | 57.3 / -12.2 / 2.51 | 2.67 | 2.29 | 2.31 |
| c6 a1.5 cal VIX>16 (gate2) | 56.9 / -11.9 / 2.51 | 2.69 | 2.27 | 2.33 |
| c6 a1.5 cal VIX>18 (gate2) | 53.3 / -10.0 / 2.47 | 2.67 | 2.20 | 2.28 |

- The pre-fix 2.53 is reproduced (2.51); the VIX gate is a plateau 13-18, not a single lucky threshold.
- Gap (raw `engine/reports/stack_vix13_check.txt`), -10% / -20% gap at 1x (corrected 2026-12-24, columns per stack_iter_check.py): live sizes VIX>13 -23.3% / -33.6% of equity,
  equity left 58.0% vs 27.6% maintenance; c6 a1.5 m2 VIX>13 -31.4% / -41.9%, equity left 47.6% vs 29.0%.
- Caveats: the rule's gain is mostly 2021 (+8 pts) and 2026 (+21 pts), flat 2022-2025 (`wheel_expiry_roll.md`); backtest sells
  the new put at the expiry close, live the next session (not modeled); no unit test for the expiry-day branch.
- Cash need (`stack_vix13_check_raw.txt`, need peak / days over equity + 1 put): wheel alone 1.03x / 0.0%, the only row
  without borrowing. Every a1.0 row 1.16x / 24.9%, every a1.5 row 1.23x / 34.2%. Need moves only with a (held-shares put
  spread size; the wheel itself is 1x in every row); c and m don't change it (calendars and spreads use spread margin).
Verdict: adopted by user decision. Go live with c3 a1 m1 + calendars only when VIX > 13 (2.37, DD -9.2); c6 a1.5 m2 only
if margin allows a -31% (1x) to -42% (1.25x) hit on a -20% gap.
