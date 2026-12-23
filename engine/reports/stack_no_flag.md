# Flagship doubt: is the Oct-Dec 2026 loss normal, and the rotation without flagship

Script: `engine/experiments/swing_wheel/stack_no_flag.py` (bad 2026-12-31 flagship row dropped for the history check).

Flagship history 2020-03+ (82 months):
- 28 losing months. 3+ month losing runs: 2021-11, 2023-10, 2026-11 (now the third).
- Worst 3-month returns: 2021-11 -15.5%, 2026-11 -9.8%, 2023-10 -9.6%, 2026-12 -9.5%. Current run is the 2nd worst, not out of range.
- DD now -14.9% (worst -28.3% on 2020-03-16). Sharpe by year 2020 2.9, 2021 0.6, 2022 1.1, 2023 1.1, 2024 1.4, 2025 2.6, 2026 1.5.

Without flagship (weights re-picked on IS, flagship forced 0):

| Variant | All CAGR/Sh/DD | IS | OOS | w/o best 10 | by year 20..26 |
|---|---|---|---|---|---|
| static: c3 core .7, shells .2, BTC .1 | 46.6/2.87/-8.7 | 3.24 | 2.36 | 2.61 | 3.5 3.1 2.6 5.0 1.1 2.3 3.7 |
| rotation by QQQ 200d | 47.9/2.96/-8.7 | 3.33 | 2.44 | 2.71 | 3.5 3.1 3.0 4.6 1.1 2.3 3.9 |
| rotation with flagship (stack_full_grid) | 58.3/3.20/-9.7 | 3.52 | 2.74 | 2.96 | 4.0 3.2 3.0 4.5 1.4 2.7 4.1 |

Rotation picks without flagship: above 200d c3 core .7, shells .2, BTC .1; below 200d c3 core .7, shells .2, put ratio .25.

Findings:
- Flagship's recent losing run is within its history (2021 was worse); not by itself a sign it broke.
- Flagship adds +0.24 all / +0.30 OOS and +10 CAGR to the rotation; dropping it costs DD only -1.0 better.
- Rotation still beats static without flagship (+0.08 OOS): the 200d switch does not depend on flagship.
