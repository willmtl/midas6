# Margin versions of the main model (2026-12-26)
Script `experiments/swing_wheel/goal_margin.py`, output `goal_margin.txt`. Main model = idle capital to the stack, overlays x0.5 after a
close with VIX/VIX3M > 1.05 (goal_round6.md). Borrowed part pays bills + 1.5%/yr. Weights refit (bound 2), same objective (max IS CAGR
with IS Sharpe >= 3.1). Cells: CAGR / Sharpe / maxDD, IS 2020-23, OOS 2024+.

| version | full | IS | OOS | Sharpe ex best 10 | bootstrap beats main | mean gross |
|---|---|---|---|---|---|---|
| main model, no margin | 69.2 / 2.99 / -13.0 | 79.0 / 3.10 | 57.4 / 2.84 | 2.73 | | 1.00 |
| overlays uncut (any cap 1.25-2) | 69.4 / 2.99 / -13.0 | 79.0 / 3.10 | 57.8 / 2.85 | 2.74 | 72% | 1.00 |
| stack 100% beside overlays, gross <= 1.25 | 89.0 / 2.99 / -15.8 | 104.6 / 3.10 | 70.7 / 2.85 | 2.73 | fails OOS Sharpe tie | 1.19 |
| stack 100% beside overlays, gross <= 1.5 | 108.3 / 3.00 / -17.8 | 129.5 / 3.10 | 83.8 / 2.90 | 2.74 | 61% | 1.34 |
| stack 100% beside overlays, gross <= 2.0 | 128.7 / 3.01 / -20.0 | 156.2 / 3.10 | 97.5 / 2.92 | 2.75 | 62% | 1.61 |
| main model x1.25 (all scaled) | 91.3 / 2.97 / -16.1 | 105.1 / 3.09 | 74.9 / 2.82 | 2.72 | | 1.25 |
| main model x1.5 (all scaled) | 115.8 / 2.96 / -19.2 | 134.3 / 3.08 | 94.1 / 2.81 | 2.70 | | 1.50 |

Findings
- Overlays use > 100% of equity on only 0.2% of days (median 28%), so removing the pro-rata cut changes nothing (+0.2 CAGR). Not worth margin.
- Real margin gain = keep the stack at 100% and run the overlays on top. Sharpe holds (2.99-3.01, OOS 2.85-2.92), CAGR scales with gross,
  drawdown grows -13 -> -18 (1.5x) -> -20 (2x). Borrowing every day. Better than scaling the whole model (same gross 1.5: 108 / 3.00 vs
  116 / 2.96 but -17.8 vs -19.2 DD and higher OOS Sharpe).
- Bootstrap only 61-62% that the levered version beats the main on both CAGR and Sharpe: the Sharpe edge is small; the gain is CAGR for DD.
- Caveats: the 1.5%/yr spread assumes IBKR Pro tier; the stack holds cash-secured puts and option spreads, so "100% stack + overlays" in
  practice means puts no longer fully cash-secured (portfolio margin or Reg T on naked puts); weights refit with bound 2 on full-history
  BTC rules. A margin call in a gap down (2020-03 style) is not modelled.
Verdict: candidate for a user who accepts margin: stack 100% + overlays on top, gross <= 1.5. Main model stays unlevered.
