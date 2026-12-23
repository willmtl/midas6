# FX carry with currency ETFs — REFUTED

Script: `engine/experiments/swing_wheel/fx_carry.py`. FXE/FXY/FXF/FXB/FXA/FXC + USD bills. Carry = each ETF's trailing 12-month
distributions / price (its foreign deposit rate net of fee) minus rf; FRED interbank-rate series timed out (2026-12-23) so this
proxy replaced them. Month-end: long top-2 carry, short bottom-2 (USD as a 0-carry leg), 10 bp/side, borrow 1%/yr.
Stream starts 2019-12 (12 months of distributions needed); the printed "to 2019 5.15" covers one month and is meaningless.

| | ex Sharpe all | IS 2020-23 | OOS 2024+ | raw all |
|---|---|---|---|---|
| FX carry alone (vol 6.0%, corr to stack 0.06) | 0.35 | -0.10 | 0.82 | — |
| stack + 0.5x | 2.19 | 2.35 | 2.00 | 2.36 |
| stack + 1x | 2.13 | 2.23 | 2.02 | 2.29 |
| stack + 2x | 1.91 | 1.90 | 1.93 | 2.05 |
| stack | 2.18 | 2.41 | 1.91 | 2.36 |

Average weights: USD +0.43, FXB +0.24, FXC +0.10, FXY -0.26, FXF -0.26 (long USD/GBP, short JPY/CHF: the classic 2022 carry trade).
Median carry vs USD bills: -1.4% (GBP) to -3.7% (JPY, CHF) after ETF fees.
Verdict: OOS helps a little (1.91 -> 2.00-2.02), IS hurts; all-period blend flat (2.19 vs 2.18). Nowhere near the 3.2 stream needed.
