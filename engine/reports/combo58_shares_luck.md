# Is pullback10's edge over next open in the 58.1% mix luck or breadth? (2026-12-25)

Script `engine/experiments/swing_wheel/combo58_shares_luck.py`, raw output `combo58_shares_luck.txt`. Shares leg 2% per trade,
rest of the mix fixed (see `combo58_shares_entry.md`).

Per trade: pullback10 171 trades, median +15.0%, p25 +4.3%, p10 -3.5%, win 82% (median IS +15.4%, OOS +13.6%);
next open 266 trades, median +7.7%, p25 -0.1%, p10 -6.4%, win 75% (median IS +9.4%, OOS +4.1%). Both cap at +20% (target).

Drop each side's best trades (mix full CAGR / Sharpe | OOS CAGR / Sharpe):

| | pullback10 | next open |
|---|---|---|
| all | 58.1 / 2.98 \| 52.7 / 2.72 | 57.6 / 2.68 \| 49.9 / 2.63 |
| drop best 10 | 57.2 / 2.97 \| 51.3 / 2.68 | 56.9 / 2.71 \| 49.6 / 2.63 |
| drop best 20 | 56.4 / 2.97 \| 51.2 / 2.68 | 56.1 / 2.76 \| 49.6 / 2.63 |
| drop best 10% | 56.7 / 2.97 \| 51.3 / 2.68 | 55.7 / 2.78 \| 49.6 / 2.63 |

By year (mix CAGR difference, pullback10 - next open): 2020 -13.5, 2021 +1.4, 2022 +2.5, 2023 -1.0, 2024 +0.3, 2025 +9.4, 2026 +0.3.

Bootstrap of trades (2000 independent draws per side): pullback10 > next open in 69% of draws on full CAGR, 100% on full Sharpe,
99% on OOS CAGR, 98% on OOS Sharpe.

Read: the Sharpe edge is broad (survives dropping the 20 best trades, every bootstrap draw), from a better middle of the
distribution (median +15% vs +8%, p25 +4% vs 0%), not a few big wins. The full-period CAGR is a tie: next open's 2020
rebound (+13.5) offsets pullback10's lead in 5 of 7 years. OOS CAGR favors pullback10 (99% of draws, +2.8 points).
