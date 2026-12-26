# Borrow stress as a gate on our techniques (2026-12-25)

Script `engine/experiments/borrow_stress_gate.py`, output `borrow_stress_gate.txt`. Stress = market hard-to-borrow share z-score (market_borrow_stress.md); high = above IS 80th pct, low = below IS 20th pct.

## Wheel stack (wheel_final_equity, 2020-03+)
- Next-20-session wheel return by state: low +1.04% (n 325), mid +1.37% (1021), high +2.04% (344; OOS +7.38, n 85). The wheel already earns more in high stress.
- Sizing gate (scales the wheel's daily return; proxy for more contracts, ignores margin and strike choice):

| | whole period | 2024+ |
|---|---|---|
| wheel alone | CAGR 31.3% Sharpe 1.83 maxDD -9.6% | 28.9% / 1.73 / -9.6% |
| 1.5x for 20 sessions after QQQ dip + stress | 35.5% / 1.76 / -9.9% | 33.7% / 1.81 / -9.6% |
| 2x after QQQ dip + stress | 39.6% / 1.67 / -12.9% | 38.5% / 1.84 / -11.5% |
| 0.5x after low stress | 29.2% / 1.77 / -9.3% | 26.0% / 1.66 / -9.2% |
| 1.5x dip + stress, 0.5x low | 33.3% / 1.70 / -9.9% | 30.7% / 1.74 / -9.3% |

1.5x: +4 points CAGR for about the same drawdown, Sharpe down over the whole period (1.83 -> 1.76), up in 2024+ (1.73 -> 1.81). Cutting size in low stress hurts. Leverage, not edge.

## Buyback authorization (>= 5% of mcap, mcap >= $1B, open -> close)
- low +0.44% (n 129), mid +0.54% (393), **high +0.27% (107), ex-top5% mean -0.39%**; IS high +0.08 vs mid +0.61, OOS +0.30 vs +0.50.
- "Skip when stress is high" is consistent in both halves but the gap (~0.25 points) is about one standard error. Weak.

## QQQ noise band intraday share trades
- Long: low +0.04 / mid +0.03 / high +0.04%; short: -0.09 / -0.09 / -0.19%. No gate.

## Verdict
No gate earns its place. Closest: skip buyback trades on high-stress days (consistent IS/OOS, weak), and 1.5x wheel sizing after dip + stress (more return, same drawdown, Sharpe flat). Paper-track both; not added to the live stack.
