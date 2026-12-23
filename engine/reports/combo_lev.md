# combo_lev: IS-fit weights up to 3x (`engine/experiments/swing_wheel/combo_lev.py`, output engine/.cache/combo_lev.txt)

Why: combo_is_fit's rsi2 weight sat at the 1.0 cap. Same cached streams (combo_all_X), bills = BIL, 0.1 grid, IS-only fit.

| set | cap | ex all | IS | OOS | CAGR | maxDD | weights |
|---|---|---|---|---|---|---|---|
| 9 streams | 1 | 2.44 | 2.63 | 2.23 | 54.32% | -11.74% | rsi2 1.0, atm small/21 0.2 |
| 9 streams | 3 | 2.43 | 2.62 | 2.23 | 51.47% | -11.38% | rsi2 1.4, short QQQ 0.1, atm small/21 0.1 |
| all 17 | 1 | 2.41 | 3.25 | 1.30 | 68.72% | -18.10% | adds CEF L/S, trend 126 |
| all 17 | 3 | 2.41 | 3.25 | 1.31 | 69.25% | -18.16% | rsi2 1.1 + same |
| stack | - | 2.19 | 2.42 | 1.91 | | | |

Verdict: leverage does not lift Sharpe (the cap was not really binding: 2.44 -> 2.43). The 9-stream blend stays best
(OOS 2.23 on this 0.1 grid with BIL bills; combo_is_fit reported 2.16 on its 0.05 grid with FRED bills).
