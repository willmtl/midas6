# p4 + 0.5 FCF yield with real borrow fees: survives, lead kept (2026-12-24)

Script: `backend/ey_explore_borrow.py` (adds `fee=` to `book()` in `backend/ey_explore.py`). Raw output: `ey_explore_borrow.txt`. Earlier: `ey_explore.md`.
Borrow: IBorrowDesk `engine/.cache/iborrowdesk/usa.parquet`, fee per short name and day, last snapshot before the day (ffill up to 5 days).
Short names with no fee row pay a fallback (0.5% or 5%; the gap between them is small, so most short weight has a real fee).
Old symbols are missing (IBorrowDesk keys on the latest ticker), so they pay the fallback.
Each measure's book is scaled once (assumed-fee book, 10% vol in-sample), so higher fees show up as lost return, not hidden by rescaling.
Sharpe: track IS 2020-03..2022 / OOS 2023+; alt IS ..2023 / OOS 2024+. p4 alone: track OOS 2.55, alt OOS 2.37. Stack alone: 2.20 / 2.17.

## p4 + 0.5 book, 10 bp a side
| case | book IS / OOS | track IS / OOS / OOS ex10 | alt IS / OOS / OOS ex10 |
|---|---|---|---|
| FCF yield, assumed GC 0.5% + HTB 5% illiquid third | 0.65 / 0.09 | 3.07 / 2.64 / 2.24 | 3.11 / 2.46 / 1.89 |
| FCF yield, real fee, missing 0.5% | 0.66 / 0.13 | 3.07 / 2.65 / 2.25 | 3.12 / 2.47 / 1.91 |
| FCF yield, real fee, missing 5% | 0.62 / 0.12 | 3.06 / 2.65 / 2.25 | 3.11 / 2.47 / 1.91 |
| FCF yield, real fee x2, missing 5% | 0.53 / 0.04 | 3.04 / 2.63 / 2.23 | 3.08 / 2.46 / 1.89 |
| earnings yield, assumed | 0.28 / -0.34 | 2.99 / 2.57 / 2.16 | 3.00 / 2.43 / 1.85 |
| earnings yield, real fee, missing 0.5% | 0.29 / -0.30 | 2.99 / 2.58 / 2.17 | 3.01 / 2.44 / 1.86 |

- Stack + 0.5 FCF yield (real fee, missing 0.5%): track OOS 38.9 / 2.20 / -11.0 -> 39.8 / 2.30 / -10.4; alt OOS 42.5 / 2.17 / -9.2 -> 43.0 / 2.26 / -9.9 (CAGR / Sharpe / maxDD). Fees x2: 2.27 / 2.24.
- Borrow paid, %/yr of the raw book: assumed 2.0-2.6 every year; real 1.8 / 1.4 / 2.6 / 2.5 / 1.5 / 1.2 / 0.7 (2020-2026). Real fees are close to the assumption in 2022-23 and lower since 2024.
- Monthly gain of p4 + 0.5 FCF yield over p4 (real fee): all n 82 sum +11.7 pp, without top 5 -3.9, without top 10% -9.9; alt IS +10.9, without top 5 -1.5; alt OOS +0.8, without top 5 -11.1.

## Verdict: lead kept, unchanged; borrow was not the weak point.
Real fees are at or below the assumed ones, so every number holds or improves by 0.01. Even doubled real fees keep OOS at 2.63 / 2.46.
The weak point is the tails: the out-of-sample gain is +0.8 pp over 36 months and depends on a few months, and the book alone has an out-of-sample Sharpe of only 0.1.
FCF yield stays a stabilizer for p4, not alpha. Earnings yield stays demoted.
