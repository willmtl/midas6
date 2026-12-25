# Parked ideas inside the full live stack (2026-12-24)

Follow-up to [ideas25_results.md](ideas25_results.md): idea 4 (in-the-money covered call after assignment) and idea 25
(conformal put strike) looked like drawdown cutters in the lean harness. Here they replace the live wheel's call delta /
put strike inside the full stack (`stack_iter_check` chain, variant "A+3D take 4x, wait"); every other leg unchanged.
Code: `engine/experiments/ideas25/stack_park.py` (PARK=base | cdX | confX | pdX). Raw lines: `ideas25_park.txt`.

Conformal strike: put strike = spot x exp(q_alpha(z) x EWMA vol x sqrt(5/252 x DTE/7)), z = realised 5-day log return /
EWMA vol, q_alpha from the trailing 3 years (only z already known at entry); same expiry as the 0.20-delta pick.

| Variant | All CAGR / Sharpe / maxDD | IS 2020-23 | OOS 2024+ | Sharpe w/o top 2 months | Worst 3 months % |
|---|---|---|---|---|---|
| Live (0.50 call, 0.20-delta put) | 46.19 / 2.34 / -10.94 | 48.64 / 2.48 / -8.24 | 44.62 / 2.24 / -10.94 | 2.14 | -7.6, -3.9, -2.8 |
| Covered call 0.60 delta | 41.77 / 2.23 / -10.36 | 42.47 / 2.31 / -8.86 | 42.29 / 2.21 / -10.36 | 2.02 | -7.4, -4.5, -2.8 |
| Covered call 0.70 delta | 40.73 / 2.21 / -10.60 | 41.69 / 2.31 / -10.17 | 40.94 / 2.16 / -10.60 | 2.00 | -7.8, -4.5, -2.9 |
| Conformal 5% | 20.91 / 1.73 / -9.98 | 15.88 / 1.61 / -9.98 | 28.66 / 1.95 / -9.09 | 1.60 | -6.1, -4.3, -3.8 |
| Conformal 7.5% | 40.69 / 2.28 / -11.89 | 38.67 / 2.21 / -11.89 | 44.53 / 2.42 / -9.81 | 2.06 | -6.7, -3.4, -2.3 |
| Conformal 10% | 43.44 / 2.36 / -10.11 | 43.31 / 2.40 / -7.98 | 44.83 / 2.37 / -10.11 | 2.15 | -7.0, -3.1, -2.1 |
| Conformal 12.5% | 41.78 / 2.22 / -10.12 | 43.19 / 2.35 / -8.17 | 41.16 / 2.12 / -10.12 | 2.01 | -7.0, -2.6, -2.1 |
| Conformal 15% | 43.95 / 2.26 / -10.61 | 42.54 / 2.22 / -8.85 | 47.09 / 2.37 / -10.61 | 2.05 | -7.4, -3.4, -2.3 |
| Plain 0.15-delta put | 25.63 / 1.82 / -9.29 | 26.66 / 2.18 / -6.62 | 25.26 / 1.57 / -9.29 | 1.70 | -6.3, -3.3, -2.7 |

## Verdicts

- In-the-money covered call (idea 4): refuted in the stack. 0.60 and 0.70 both lose CAGR and Sharpe in IS and OOS;
  drawdown better by under 1 point.
- Conformal strike (idea 25): not adopted. 10% is a lone peak in full-period Sharpe (2.28 / 2.36 / 2.22 / 2.26 across
  7.5 / 10 / 12.5 / 15% vs 2.34 live); every setting is worse than live IS (2.21-2.40 vs 2.48) and loses 2-5 CAGR points.
  OOS is above live at 3 of 4 settings (2.37-2.42 vs 2.24) but that is one 2-year window against a consistent IS
  deficit. Worst months are shallower (third-worst -2.1 to -2.3 vs -2.8). Watch item: recheck OOS in mid-2027.
- The conformal rule is not just a lower delta: a fixed 0.15-delta put drops to 1.57 OOS Sharpe.
