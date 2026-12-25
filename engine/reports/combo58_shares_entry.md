# Shares leg entry in the 58.1% long-only mix: next open vs pullback10 (2026-12-25)

Script `engine/experiments/swing_wheel/combo58_shares_entry.py`, raw output `combo58_shares_entry.txt`.
Mix fixed: guarded stack + pullback10 swing sleeve 1, buyback day trade 0.1, noise band 0.4; only the shares leg (P) is rebuilt
from `engine/.cache/swing_entry.csv` / `swing_entry3.csv` paths. The cached P reproduces 58.1% exactly.
Columns: CAGR / excess Sharpe / maxDD, full 2020-03..2026-11 | IS 2020-23 | OOS 2024+; ex top10 = Sharpe without the 10 best days.

| shares leg | trades | full | IS | OOS | ex top10 |
|---|---|---|---|---|---|
| none | 0 | 50.0 / 2.80 / -11.3 | 51.9 / 3.02 | 47.5 / 2.55 | 2.55 |
| **pullback10, 2% per trade (live)** | 171 | **58.1 / 2.98 / -11.3** | 62.4 / 3.20 | **52.7 / 2.72** | **2.75** |
| pullback10, 3% | 171 | 62.1 / 2.91 / -11.3 | 67.5 / 3.01 | 55.3 / 2.77 | 2.71 |
| next open 4% + pullback10 3%-day, 2% | 274 | 57.8 / 2.69 / -13.1 | 64.1 / 2.74 | 50.0 / 2.64 | 2.45 |
| next open 4% only, 2% | 266 | 57.6 / 2.68 / -13.1 | 63.8 / 2.73 | 49.9 / 2.63 | 2.45 |
| both entries, 1% | 437 | 58.0 / 2.86 / -11.3 | 63.3 / 2.99 | 51.3 / 2.68 | 2.63 |
| both entries, 2% | 437 | 65.3 / 2.46 / -18.0 | 73.7 / 2.37 | 55.2 / 2.75 | 2.29 |

Leg alone (10% per trade): pullback10 Sharpe IS 0.86 / OOS 1.25; next open IS 0.61 / OOS 0.65 (worst day -42% vs -17%).

Read: swapping to next open costs Sharpe (2.98 -> 2.68), OOS CAGR (52.7 -> 49.9) and DD (-11.3 -> -13.1); its IS CAGR edge
(+1.4) comes from the 2020 rebound and does not survive OOS. Adding next open on top of pullback10 raises CAGR only by adding
exposure: at the same OOS result (55%), pullback10 at 3% keeps DD -11.3% and Sharpe 2.91 vs -18.0% / 2.46. Keep pullback10 only.
