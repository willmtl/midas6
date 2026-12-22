
**Why the stack lost ~0.35 Sharpe after main's fixes: expiry-day roll fills (2026-12-22)** (`engine/experiments/wheel_expiry_roll.py`,
output `engine/reports/wheel_expiry_roll.txt`). Correction to the entry above: the copied lines of `wheel_leads_combo.py` did not
change; the drop is in the wheel itself (wheel alone 31.5/-10.5/1.77 to 25.9/-10.5/1.55, OOS 1.68 to 1.29).
- Cause: `fquote` (eb7228d). A put rolled on a fall is bought back the next session; when that session is expiry day the old
  `quote` had no surface row, so the roll was skipped and the put settled. Now it is bought back at the raw chain's ask: 96 rolls
  instead of 64. Main's 9eaf76b changed `wheel_live.py` the same way (it used to skip it).
- Rule "don't roll a put that expires next session" (`roll_if`) on current code gives back the old wheel exactly: 31.50/-10.48/1.77,
  IS 1.83, OOS 1.68, 2021+ 1.69 (same as fquote reverted).
- Not a steady cost saving: daily return gap rule minus current sums to +30 pts, of which 2026 +21.2, 2021 +8.0, 2022 +1.8,
  2023-2025 -0.3/-0.3/-0.5. 906 days differ (paths diverge); top 5 days are 25% of it, one of them -2.35.
Verdict: the 2.53 stack rested on this rule, and the rule's gain is two years (2021, 2026) of path luck, flat 2022-2025. Not
adopted; the old 2.5 is not recoverable honestly this way. Next: re-run the leg and VIX-gate grids on the fixed wheel.
