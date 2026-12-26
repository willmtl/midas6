# Classic growth / cyclical / safety rotation on the main strategy (2026-12-26)

Scripts: `engine/experiments/swing_wheel/goal_rotation.py` (overlay gate, idle collateral, hedge sleeve),
`goal_rotation_wheel.py` (wheel underlying by phase). Raw output: `goal_rotation.txt`, `goal_rotation_wheel.txt`.
- Phase from prior-close gauges, each ratio vs its 200-session mean: XLY/XLP, HYG/IEF, CPER/GLD. Safety = 2 of 3 weak;
  cyclical = not safety and IWM/QQQ strong; growth = the rest.

## 1. Wheel + monthly put spread on the phase's sector: refuted
Read at month-end: growth QQQ, cyclical XLF+XLI, safety XLP+XLV. Stitched returns, switching costs ignored (flatters it).

| | full CAGR / Sharpe | 2020-23 | 2024+ | ex best 10 Sharpe |
|---|---|---|---|---|
| rotation wheel + spread | 6.64 / 0.62 | 4.42 / 0.42 | 9.58 / 0.91 | 0.25 |
| QQQ wheel + spread | 28.90 / 1.93 | 33.00 / 2.05 | 23.80 / 1.78 | 1.59 |

- In "safety" days QQQ wheel + spread made +211.9% compounded vs +5.5% for XLP/XLV; "cyclical" days +20.8% vs -1.7%.
- The classic gauges do not time QQQ: safety phases (673 of 1715 days) were mostly good QQQ periods.

## 2-4. Overlay gate, idle collateral, hedge sleeve
Pending: first run failed on a missing study cache file (`combo_longonly3_S.parquet`, copied from another worktree); rerun in progress.
