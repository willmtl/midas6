# Free futures trend / momentum on the mix (2026-12-23, Sharpe-4 goal)

Script `engine/experiments/swing_wheel/stack_futures_trend.py`, raw `stack_futures_trend.txt`. 26 yfinance continuous futures
(equity index, rates, metals, energy, grains, softs, cattle, G10 FX), 10% vol per market, 2 bp turnover cost, no roll adjustment.

- TSMOM (63/126/252d and blend) and cross-sectional 252d momentum: IS ~0.7, OOS -0.15 to 0.37; 2023-2026 flat to negative.
  None clears the lift bar (>= 2.24); the IS-picked weight lowers mix OOS to 2.43-2.51.
- Consistent with the managed-futures ETFs (DBMF / KMLM / CTA, sharpe3.py round 10). FX carry proxy DBV was tested there too.
- Sharpe 4 still unreached: best honest 3.01 full / 2.60 OOS; hindsight max 3.27 / 3.30 (stack_tangency.md).
