# Shares leg as short puts instead of shares (2026-12-26)

User idea: "we could also sell put on those instead". Scripts: `engine/experiments/swing_wheel/shares_put.py` (per trade) and
`shares_put_mix.py` (inside the main strategy). Raw output: `shares_put.txt`, `shares_put_mix.txt`.

Setup:
- Same trades as the main strategy's shares leg (pullback10, cap 20 open). Only 78 of the 126 have an EOD chain.
- Cash-secured put sold at the bid on the entry day. 0.50 or 0.30 delta (Black-Scholes from the mid), first expiry 21-45 days.
- Two exits: held to expiry, or bought back at the ask on the shares' exit day.
- Shortcut: EOD quotes only.

## Per trade (78 trades, per $1 of collateral)
| version | mean | median | p10 | p90 | worst | win | IS / OOS median |
|---|---|---|---|---|---|---|---|
| shares | +9.56% | +12.56% | -5.12% | +20.00% | -28.1% | 77% | +9.99 / +19.01 |
| put 0.50 to expiry | +4.16% | +4.67% | -0.36% | +7.65% | -7.8% | 88% | +4.61 / +4.76 |
| put 0.30 to expiry | +2.50% | +2.70% | +1.24% | +3.94% | -6.2% | 96% | +2.63 / +2.89 |

Split by tails (medians):
- Best 10% of shares trades: shares +22.4%, put 0.50 +6.1%. The put caps the rebound, and the rebound is the whole point of the leg.
- Worst 10%: shares -11.4%, put 0.50 -2.1%.

## Inside the main strategy (78 trades; rest of the weights fixed; overlays cut pro rata above equity)
| leg weight (per trade) | shares IS / OOS CAGR, Sharpe | put 0.50 delta | put 0.30 delta |
|---|---|---|---|
| 0% | 71.8 / 2.84, 52.8 / 2.66 | same | same |
| 72% (3.6%) | 74.9 / 3.05, 54.9 / 2.77 | 71.6 / 2.83, 52.0 / 2.64 | 70.2 / 2.85, 51.5 / 2.64 |
| 100% (5.0%) | 76.0 / 3.05, 55.7 / 2.79 | 71.5 / 2.82, 51.7 / 2.63 | 69.6 / 2.85, 51.0 / 2.63 |

Verdict: refuted. At every weight, the puts score worse than having no leg at all. The capital comes out of the stack, which already
sells QQQ puts at a better return, and a short put adds no diversification. Shares win through the sharp-selloff rebounds, where they
have a negative correlation with the stack. Keep shares.
