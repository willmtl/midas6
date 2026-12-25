# Cap on open shares-leg trades in the 58.1% mix

2026-12-25. Script `engine/experiments/swing_wheel/combo58_shares_cap.py`, raw output `combo58_shares_cap.txt`.
Doc section 7 flagged "a cap, say 20 open trades ... untested"; `combo58_shares_size.md` found 52 open trades on 2020-04-07.
Rule: skip a new shares-leg trade while `cap` trades are open (first come by entry date). Rest of the mix fixed. IS < 2024.

## Grid (selected rows)

| cap / size | trades | full CAGR / Sharpe / DD | IS | OOS | ex-2020 | drop best 20 | peak gross |
|---|---|---|---|---|---|---|---|
| none / 2% (live) | 171 | 58.1 / 2.98 / -11.3 | 62.4 / 3.20 / -8.0 | 52.7 / 2.72 / -9.3 | 51.7 / 2.93 | 56.4 / 2.97 | 104% |
| none / 3% | 171 | 62.1 / 2.91 / -11.3 | 67.5 / 3.01 / -8.4 | 55.3 / 2.77 / -9.4 | 53.9 / 2.97 | 59.6 / 2.93 | 156% |
| 15 / 4% | 115 | 58.5 / 3.07 / -11.3 | 62.5 / 3.34 / -8.8 | 53.6 / 2.74 / -9.6 | 54.0 / 2.98 | 55.1 / 2.98 | 72% |
| **20 / 4%** | 126 | **60.0 / 3.05 / -11.3** | **63.7 / 3.27 / -8.8** | **55.4 / 2.78 / -9.6** | **54.9 / 2.99** | **56.6 / 3.01** | **92%** |
| 30 / 4% | 146 | 62.5 / 2.92 / -11.3 | 66.1 / 3.01 / -8.9 | 57.9 / 2.79 / -9.6 | 56.2 / 2.99 | 59.1 / 2.93 | 132% |
| 10 / 4% | 101 | 56.8 / 3.05 / -11.3 | 60.7 / 3.35 / -8.8 | 52.0 / 2.70 / -9.6 | 53.1 / 2.97 | 53.5 / 2.93 | 48% |

By year, cap 20 / 4% vs live: 2020 101.4 vs 111.2 (cap binds in the crash cluster), 2021 +1.5, 2022 +8.9, 2023 +2.0,
2024 -0.2, 2025 +7.1, 2026 +3.1. Worst day -4.6% both. Yearly max DD within 0.5 points of live.

## Read
Cap 20 + 4% per trade beats live on full, IS, OOS, ex-2020 and drop-best-20 (CAGR and Sharpe), with lower peak shares
exposure (92% vs 104%). It works by sizing up normal entries and refusing the late pile-up in a crash. Costs: OOS DD -9.6 vs
-9.3; worse 2020. Size/cap picked from a 15-cell grid (IS also ranks it above live); neighbours (cap 15-30 at 3-4%) all hold
up, cap 10 does not. Not wired into the live advisor (needs user decision).
