# Drawdown goal, round 3: robustness of the equal-CAGR answer (2026-12-26)
Candidate from round 1, nothing refit: buyback cap 12% per name + GLD 10% sleeve pro rata, whole book scaled until full CAGR = main
(borrowed part pays bills + spread). Script `experiments/swing_wheel/goal_dd3.py`, output `goal_dd3.txt`.

| | full CAGR / Sharpe / DD | IS CAGR / DD | OOS CAGR / DD | top-5 DD avg |
|---|---|---|---|---|
| main model | 69.2 / 2.99 / -13.0 | 79.0 / -8.3 | 57.4 / -13.0 | -9.0 |
| candidate x1.103, spread 1.5% | 69.2 / 3.01 / -10.5 | 78.0 / -8.2 | 58.6 / -10.5 | -8.6 |
| candidate x1.107, spread 3.0% | 69.2 / 3.00 / -10.5 | 78.0 / -8.3 | 58.5 / -10.5 | -8.6 |
| candidate x1.10 fixed, spread 3.0% | 68.7 / 3.00 / -10.4 | 77.4 / -8.2 | 58.1 / -10.4 | -8.5 |

- Main's 10 best days removed from both: main 56.8%, candidate 57.0%.
- Episodes: 2024-03 -13.0 -> -10.3, 2020-03 -7.5 -> -7.0; others unchanged within 0.6 pt (2024-07 -8.1 -> -8.4).
- By year CAGR: candidate higher in 2020, 2021, 2024, 2025; lower in 2022, 2023, 2026.

Verdict: meets the goal (same CAGR, max DD -13.0 -> -10.5, OOS CAGR and DD both better), robust to doubled borrow spread and to
best-day removal. Costs 10% margin. Caveat: the max-DD cut comes from one episode (2024-03, single-name buyback concentration);
typical drawdowns barely move, so expect "worst case a bit better", not "smoother". Not in plan_live yet (needs a 1.10 gross preset
with the per-name cap and GLD 10%).
