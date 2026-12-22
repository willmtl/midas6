# ttt_25_dd_attribution

Item 25, drawdown source attribution for the live stack (A+3D take 4x, wait; 1x all-in, 2020-03+), from the per-leg daily
returns of ttt_stack_legs.py (cached QQQ EOD chains; run that first). Legs: wheel (puts / assigned shares / calls), A
(held-shares put spread, incl. its assignment-to-next-open adj), D (3x weekly double calendar, incl. margin interest), H (2/8%
put spread, take 4x). Every drawdown of the stack deeper than 4% (peak -> trough -> recovery): exact additive contribution
of each leg to the peak-to-trough loss (sum of r_leg x equity_{t-1} / equity_peak), share of sessions each leg was inactive
(zero P&L), the wheel's loss on share-held vs put days, QQQ move, each leg's correlation with QQQ inside the window
(shared exposure), diversifiers (legs with a gain), and recovery time. Checked against swing_calls.md ('full DD -10.98 is
the wheel's').
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_25_dd_attribution.py
shortcut: leg P&L / wheel-alone equity applied to the stack's equity (stack_realism.comp), so legs are additive by
  construction; the L late-take leg is not in this variant; 1x, not the 1.25x account.

| peak | trough | DD % | sess to trough | sess to recover | QQQ % | wheel | A | D | H | wheel on held days | inactive % (A/D/H) | corr w/ QQQ (wheel/A/D/H) | diversifiers |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2020-03-30 | 2020-04-03 | -6.00 | 4 | 3 | -4.5 | -4.26 | 0.16 | -1.59 | -0.31 | -4.26 | 0/0/25 | 1.00/0.74/-0.81/-0.73 | A |
| 2020-09-02 | 2020-09-08 | -8.24 | 3 | 122 | -10.8 | -10.58 | -0.57 | 0.21 | 2.69 | -10.58 | 0/0/0 | 1.00/0.94/0.39/-0.94 | D, H |
| 2021-09-07 | 2022-01-27 | -7.28 | 99 | 18 | -10.7 | -9.18 | 0.49 | -1.13 | 2.53 | -3.13 | 0/0/11 | 0.79/0.50/0.09/-0.85 | A, H |
| 2022-06-09 | 2022-06-16 | -6.00 | 5 | 5 | -9.4 | -7.85 | -0.76 | -0.17 | 2.78 | -3.68 | 0/40/0 | 0.99/0.99/0.29/-0.99 | H |
| 2023-10-16 | 2023-10-26 | -5.50 | 8 | 6 | -7.0 | -6.81 | -1.43 | 0.82 | 1.91 | -6.81 | 0/0/0 | 1.00/0.91/-0.32/-0.95 | D, H |
| 2023-12-26 | 2024-01-04 | -11.22 | 6 | 33 | -3.6 | -3.29 | -3.36 | -4.95 | 0.38 | -3.29 | 0/0/50 | 1.00/0.63/-0.35/-0.27 | H |
| 2024-03-07 | 2024-04-19 | -9.16 | 30 | 40 | -6.9 | -6.61 | -4.52 | -0.00 | 1.97 | -6.61 | 0/0/0 | 1.00/0.57/0.28/-0.95 | H |
| 2024-07-10 | 2024-07-24 | -9.35 | 10 | 150 | -7.9 | -7.47 | -3.56 | -1.17 | 2.85 | -7.47 | 0/0/0 | 1.00/0.52/0.37/-0.96 | H |
| 2025-04-03 | 2025-04-08 | -7.41 | 3 | 1 | -7.7 | -7.20 | -0.78 | -1.07 | 1.65 | 0.00 | 0/0/0 | 1.00/1.00/0.93/-0.99 | H |
| 2025-04-14 | 2025-04-21 | -4.56 | 4 | 3 | -5.3 | -5.04 | -1.13 | -0.60 | 2.20 | -5.04 | 0/0/0 | 1.00/0.76/-0.92/-0.97 | H |
| 2026-06-03 | 2026-06-10 | -8.10 | 5 | 88 | -6.8 | -6.47 | -2.15 | -1.69 | 2.20 | -6.47 | 0/0/0 | 1.00/0.79/0.88/-0.99 | H |
| 2026-11-03 | 2026-11-05 | -4.37 | 2 | 7 | -5.6 | -3.35 | -0.73 | -1.62 | 1.34 | 0.00 | 0/0/0 | 1.00/1.00/1.00/-1.00 | H |

12 drawdowns deeper than 4% (IS 2020-23: 6, OOS 2024+: 6); stack 1x all-in max DD -11.22% on 2024-01-04.
Summed over all episodes, peak-to-trough contribution (% of peak equity): wheel -78.12, A -18.32, D -12.95, H +22.20.
Episodes where the wheel is the largest loss: 11 of 12; where H is a diversifier: 11; where D adds to the loss: 10; where A adds to the loss: 10.
Recovery sessions: median 12, max 150; still open: 0.
Leg share of the summed loss excluding the deepest episode: wheel -74.83, A -14.97, D -8.00, H +21.82.

