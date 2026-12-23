# Faster trend gates on flagship inside the QQQ-200d rotation

Script: `engine/experiments/swing_wheel/stack_flag_gate.py`. Rotation weights from stack_full_grid fixed (no refit); gate turns only flagship (0.1 in up regime) to cash, using yesterday's close.

| Gate on flagship | All CAGR/Sh/DD | IS | OOS | w/o best 10 | flagship on | mix Jul-Nov 2026 |
|---|---|---|---|---|---|---|
| none (current rotation) | 58.3/3.20/-9.7 | 3.52 | 2.74 | 2.96 | 100% | +11.4% |
| QQQ > 50d | 56.6/3.16/-9.8 | 3.51 | 2.67 | 2.92 | 66% | +10.5% |
| QQQ > 100d | 56.0/3.14/-9.7 | 3.44 | 2.73 | 2.90 | 70% | +11.2% |
| QQQ 50d > 200d | 55.0/3.10/-9.7 | 3.40 | 2.70 | 2.86 | 70% | +11.4% |
| flagship equity > its 50d | 56.1/3.15/-9.5 | 3.51 | 2.66 | 2.92 | 71% | +9.7% |
| flagship equity > its 100d | 55.5/3.13/-9.6 | 3.43 | 2.72 | 2.89 | 74% | +11.6% |

Findings:
- Every faster gate lowers Sharpe (IS and OOS) and CAGR; none cuts DD. Flagship's wins come in rebounds that a trend gate misses.
- Flagship is only 0.1 of the stack: its -9.5% Oct-Dec run costs the stack ~1%; the full rotation still made +11.4% Jul-Nov 2026.
- Keep flagship ungated at 0.1 above QQQ 200d; size, not a gate, is the risk control.
