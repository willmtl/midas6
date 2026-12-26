# Goal round 11: stack-level VIX moves (low-VIX swap to QQQ, stack cut after VIX/VIX3M spike)

Goal: Sharpe >= 3.0 at full CAGR >= main (69.8%), no leverage, no margin. Real bills (DTB3).
Script `engine/experiments/swing_wheel/goal_round11.py`, output `goal_round11.txt`.

Baseline main + VIX gate: full 69.8% / 2.85, IS 79.4 / 3.02, OOS 58.2 / 2.61, ex10 2.58, DD -12.9%.

## Stack and QQQ by prior VIX close (excess over bills)
| VIX | days | stack Sharpe | stack ann | QQQ Sharpe | QQQ ann | corr |
|---|---|---|---|---|---|---|
| <13 | 4% | 1.78 | +24.1% | 2.27 | +26.0% | +0.71 |
| 13-15 | 12% | -0.30 | -3.7% | 0.01 | +0.2% | +0.51 |
| 15-20 | 42% | 2.02 | +25.1% | 0.07 | +1.2% | +0.39 |
| 20-30 | 34% | 3.10 | +44.2% | 0.96 | +25.8% | +0.31 |
| 30+ | 9% | 4.11 | +86.4% | 1.59 | +78.3% | +0.69 |

The stack is weak only at VIX 13-15, and QQQ is flat there too, so there is nothing to swap into.

## Results (no variant passes)
- Low-VIX swap (part of the stack's capital in QQQ shares, 2 bp per switch):
  - VIX<13 or <15 at 25-50%: at most 70.2% / 2.86 (VIX<15, 50%). That is +0.01 Sharpe, which is noise.
  - VIX<17 makes it worse (68.0 / 2.79 at 25%, 66.2 / 2.70 at 50%).
- Stack cut after VIX/VIX3M > 1.0 or 1.05 (x0.5 or x0.75, freed capital in bills): 68.5-69.5% / 2.83-2.86. Backwardation is when the stack earns the most (VIX 30+ gives Sharpe 4.1), so cutting it there costs return.
- Refits:
  - Keep return stays at 2.85-2.86 everywhere.
  - Main objective reaches 2.91-2.92, but only at 66-67% CAGR.

## Verdict
Refuted. VIX-based timing of the stack adds nothing. The stack's edge rises with VIX, and the one weak band (13-15) has no better use for the capital.
