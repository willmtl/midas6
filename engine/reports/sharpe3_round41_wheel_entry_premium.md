# Sharpe-3 round 41: wheel entry day and fixed-premium strike (2026-12-24) — refuted

Scripts: `engine/experiments/sharpe3_wheel_items.py` (runs the live QQQ wheel and its variants on the cached 15:50 chains, lev 1),
`backend/sharpe3_round41.py` (swaps the wheel leg inside the four-signal portfolio: p4' = p4 - stack + variant wheel + other stack legs,
then the round-33 turbulence gate and + .5 earnings yield). Backlog 1 and 18.

Variants: puts sold only on Friday signals, only on Monday signals (weekend theta); the 7-day put whose mid / spot is nearest a fixed
premium (0.2%, 0.3%, 0.4%, 0.6%) instead of the 0.20 delta. The live rerun matches the cached wheel leg (corr 1.000).

| wheel | wheel IS | wheel OOS | p4' IS | p4' OOS | + turbulence + .5 EY IS | OOS | OOS no-10-best |
|---|---|---|---|---|---|---|---|
| live (0.20 delta, every signal) | 1.73 | 1.83 | 2.83 | 2.57 | 2.98 | 2.91 | 2.50 |
| puts Friday only | 1.28 | 1.15 | 2.45 | 2.16 | 2.59 | 2.50 | 2.05 |
| puts Monday only | 1.10 | 1.71 | 2.49 | 2.54 | 2.82 | 2.83 | 2.41 |
| premium 0.20% | 0.76 | 1.16 | 2.58 | 2.13 | 2.61 | 2.44 | 2.00 |
| premium 0.30% | 1.49 | 1.35 | 2.96 | 2.24 | 3.00 | 2.53 | 2.09 |
| premium 0.40% | 1.21 | 1.14 | 2.72 | 2.09 | 2.73 | 2.40 | 1.95 |
| premium 0.60% | 1.38 | 1.49 | 2.68 | 2.32 | 2.73 | 2.62 | 2.20 |

Verdict: refuted. Restricting entry days cuts trades and Sharpe in both halves; Friday-only is worst, so there is no weekend-theta edge.
The fixed-premium strike drifts with volatility (closer to the money when vol is low, further when high); the only IS winner (0.3%, 3.00 vs 2.98)
loses .38 OOS and the no-10-best falls in every variant. The 0.20 delta stays. Backlog 1 and 18 closed.
