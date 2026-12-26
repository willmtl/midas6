# Goal round 2: weight bound 2, shares leg on a wider universe (2026-12-26)

Script: `engine/experiments/swing_wheel/goal_round2.py`. Raw output: `goal_round2.txt`.
- No margin on any day: overlays are cut pro rata above equity.
- Same fit and pass rule as round 1 (`goal_regime.md`).
- Main: 67.3 / 2.97, IS 77.4 / 3.10, OOS 55.3 / 2.80, ex best 10 days 2.71.

| candidate | full | IS | OOS | ex best 10 | shares weight |
|---|---|---|---|---|---|
| main, bound 2 | same as main (the IS fit doesn't move) | | | | 0.72 |
| overlays x0.5 while QQQ < 200d, bound 2 | **67.5 / 2.99** / -13.3 | 75.9 / 3.10 | **57.3 / 2.84** | 2.73 | 1.28 (6.4% per trade above the 200-day, 3.2% below) |
| top-300 universe, cap 20 / 30 | 59.7 / 2.95, 58.8 / 2.97 | 66.9, 65.0 | 50.8 / 2.74, 51.1 / 2.80 | 2.70, 2.72 | |
| main + top-300, cap 20 / 30 | 59.4 / 2.95, 57.7 / 2.97 | 66.2, 64.3 | 51.1 / 2.76, 49.6 / 2.79 | | |
| wider universes, x0.5 below 200d | 60.3-62.6 / 2.97-2.98 | | 52.3-53.4 / 2.80-2.83 | | |

Verdict:
- **Wider universe: refuted.** The top-300 list's pullback10 trades (250 names) dilute the main list's 97 names. CAGR drops 5-10 points.
- **Halving the overlays below the 200-day with weight bound 2: lead.** Full and OOS beat the main on both CAGR and Sharpe. Fails the strict rule only on IS CAGR (-1.5). Robustness check in round 3 (`goal_round3.md`).
