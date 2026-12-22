# ttt_54_delayed_liquidation

Item 54, does delayed liquidation (a trading halt) change which strategies survive a drawdown? Live stack legs from
ttt_stack_legs.py (wheel, A incl. assignment adj, D incl. margin interest, H; % of equity a day, 1x all-in, 2020-03+).
Per-leg kill switch: leg i's cumulative P&L (sum of its daily returns, % of equity) falls more than theta_i below its running
peak -> liquidation order at that close. theta_i = k x the leg's IS (2020-23) daily std x sqrt(63), k = 1.5 / 2 / 3.
Delay L = 0 / 1 / 2 / 3 / 5 sessions: the leg keeps its P&L through t+L; at t+L the order is re-checked and filled only if
the leg is still in breach (else cancelled: the leg survives). A liquidated leg sits out 63 sessions, then restarts with its
peak reset. 'Survival set' = (leg, stop date) pairs filled; compared with L = 0 (Jaccard), stops cancelled by the halt,
the leg's P&L inside the halt window (tails), stack metrics, IS 2020-23 / OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_54_delayed_liquidation.py
shortcut: a halt delays only the liquidation; the leg's own path (marks) keeps running as if quoted; a stopped leg's return
  is 0 (cash, no T-bill); legs are stopped independently (no portfolio-level stop).

No stops: CAGR 45.28, Sharpe 2.31, Omega 1.62, MaxDD -11.22.

| k | delay | stops filled | cancelled by halt | Jaccard vs L=0 | halt P&L q10 / q50 / q90 (% eq) | CAGR | Sharpe | Omega | MaxDD | IS Sharpe/Omega | OOS Sharpe/Omega | filled per leg (wheel/A/D/H) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1.5 | 0 | 15 | 0 | 1.00 | 0.00 / 0.00 / 0.00 | 45.78 | 2.25 | 1.61 | -10.30 | 2.39/1.67 | 2.08/1.54 | 0/3/5/7 |
| 1.5 | 1 | 15 | 3 | 0.67 | -0.17 / -0.00 / 0.14 | 44.96 | 2.22 | 1.60 | -10.30 | 2.37/1.66 | 2.03/1.53 | 0/3/5/7 |
| 1.5 | 2 | 15 | 2 | 0.76 | -0.46 / -0.13 / 0.23 | 44.18 | 2.18 | 1.59 | -10.85 | 2.33/1.65 | 1.99/1.51 | 0/3/5/7 |
| 1.5 | 3 | 14 | 1 | 0.81 | -0.70 / -0.26 / 0.22 | 44.41 | 2.19 | 1.59 | -10.85 | 2.33/1.65 | 2.01/1.52 | 0/2/5/7 |
| 1.5 | 5 | 13 | 2 | 0.56 | -0.53 / -0.18 / 0.42 | 44.97 | 2.21 | 1.60 | -10.85 | 2.34/1.66 | 2.05/1.53 | 0/2/4/7 |
| 2 | 0 | 9 | 0 | 1.00 | 0.00 / 0.00 / 0.00 | 44.30 | 2.23 | 1.59 | -11.82 | 2.26/1.62 | 2.19/1.56 | 0/2/2/5 |
| 2 | 1 | 9 | 1 | 0.80 | -0.11 / -0.05 / 0.03 | 43.78 | 2.21 | 1.59 | -12.09 | 2.26/1.62 | 2.14/1.55 | 0/2/2/5 |
| 2 | 2 | 9 | 3 | 0.80 | -0.26 / -0.14 / 0.42 | 44.42 | 2.24 | 1.60 | -12.46 | 2.26/1.62 | 2.22/1.58 | 0/2/2/5 |
| 2 | 3 | 9 | 2 | 0.64 | -0.37 / -0.28 / 0.41 | 44.36 | 2.24 | 1.60 | -12.39 | 2.26/1.62 | 2.22/1.58 | 0/2/2/5 |
| 2 | 5 | 8 | 5 | 0.55 | -0.80 / 0.03 / 0.51 | 44.50 | 2.24 | 1.60 | -11.37 | 2.24/1.61 | 2.24/1.58 | 0/1/2/5 |
| 3 | 0 | 5 | 0 | 1.00 | 0.00 / 0.00 / 0.00 | 44.80 | 2.28 | 1.62 | -11.22 | 2.43/1.68 | 2.10/1.54 | 0/1/1/3 |
| 3 | 1 | 5 | 1 | 0.67 | -0.09 / -0.00 / 0.08 | 44.73 | 2.27 | 1.61 | -11.22 | 2.45/1.68 | 2.05/1.53 | 0/1/1/3 |
| 3 | 2 | 5 | 2 | 0.43 | -0.31 / -0.00 / 0.17 | 45.32 | 2.30 | 1.62 | -11.22 | 2.45/1.68 | 2.12/1.55 | 0/1/1/3 |
| 3 | 3 | 5 | 1 | 0.67 | -0.23 / -0.00 / 0.23 | 45.35 | 2.30 | 1.62 | -11.22 | 2.45/1.68 | 2.12/1.55 | 0/1/1/3 |
| 3 | 5 | 5 | 1 | 0.67 | -0.47 / -0.11 / 0.66 | 45.39 | 2.30 | 1.62 | -11.22 | 2.44/1.67 | 2.13/1.56 | 0/1/1/3 |

k=1.5 L=0: thresholds (% eq) wheel 12.41, A 2.36, D 3.17, H 5.18; filled: A 2024-01-04, A 2024-04-17, A 2024-07-24, D 2021-05-28, D 2022-02-01, D 2023-09-21, D 2023-12-27, D 2024-12-04, H 2020-06-05, H 2021-02-02, H 2021-08-09, H 2023-05-26, H 2024-01-09, H 2025-05-12, H 2026-05-28
k=1.5 L=5: thresholds (% eq) wheel 12.41, A 2.36, D 3.17, H 5.18; filled: A 2024-01-04, A 2024-04-18, D 2021-05-28, D 2022-03-18, D 2023-09-21, D 2024-12-04, H 2020-06-16, H 2021-02-02, H 2021-08-09, H 2023-05-26, H 2024-01-09, H 2025-05-12, H 2026-05-28; cancelled: D 2022-02-01, H 2020-06-05
k=2 L=0: thresholds (% eq) wheel 16.54, A 3.15, D 4.22, H 6.91; filled: A 2024-01-04, A 2024-04-18, D 2021-09-13, D 2023-12-27, H 2020-07-08, H 2021-04-08, H 2023-06-28, H 2024-03-01, H 2025-06-24
k=2 L=5: thresholds (% eq) wheel 16.54, A 3.15, D 4.22, H 6.91; filled: A 2024-04-18, D 2021-09-13, D 2023-12-27, H 2020-07-27, H 2021-04-08, H 2023-06-28, H 2024-03-12, H 2025-06-24; cancelled: A 2024-01-04, A 2024-01-17, H 2020-07-08, H 2020-07-17, H 2024-03-01
k=3 L=0: thresholds (% eq) wheel 24.81, A 4.72, D 6.34, H 10.37; filled: A 2024-04-18, D 2024-01-03, H 2021-02-12, H 2024-12-04, H 2025-10-20
k=3 L=5: thresholds (% eq) wheel 24.81, A 4.72, D 6.34, H 10.37; filled: A 2024-04-18, D 2024-01-03, H 2021-03-31, H 2024-12-04, H 2025-10-20; cancelled: H 2021-02-12

