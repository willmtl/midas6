# Stress put hedge on the stack: tuned, keep as lead (2026-12-24)

Source: `reports/stack_put_hedge.md` (QQQ day below -2%, 3% out-of-the-money 7-day put, hold 5, budget 0.25%).
Script: `experiments/swing_wheel/stack_put_hedge_grid.py`; grid: `reports/stack_put_hedge_grid.csv`, log `stack_put_hedge_grid.txt`.

## Setup
- Base: live stack + pullback sleeve (30%, 5 slots), same as the source report.
- Put: QQQ 15:50 chains; buy at ask the session after the signal day, mark at mid, sell at bid (real spreads).
- Grid: trigger (QQQ day below -1.5 / -2 / -2.5 / -3%) x strike 1/3/5% out of the money x expiry 7/14/30 days x
  hold 3/5/10 days x budget 0.25/0.5% x exit on rebound (no/yes) = **432 variants**.
- Pick on in-sample 2020-23 Sharpe only, out-of-sample 2024+ untouched.
- 2026-12-24 chain files were filled with the 12-23 file (ThetaData down); affects the last day only.

## Result (CAGR / Sharpe / maxDD)
| | all | in-sample 2020-23 | out-of-sample 2024+ |
|---|---|---|---|
| stack + sleeve | 47.76 / 2.45 / -10.98 | 50.80 / 2.59 / -6.99 | 43.93 / 2.27 / -9.19 |
| original rule (-2%, 3%, 7d, hold 5, 0.25%) | 46.82 / 2.45 / -10.98 | 48.70 / 2.54 / -6.34 | 44.44 / 2.35 / -8.44 |
| **tuned (-2.5%, 3%, 14d, hold 10, 0.5%)** | 47.33 / 2.54 / -10.98 | 51.03 / 2.69 / -5.83 | 42.69 / 2.35 / -9.22 |

Plateau (median in-sample Sharpe per value): trigger -2.5% 2.59 / -3% 2.58 best; strike 1% 2.58 > 3% 2.56 > 5% 2.55;
expiry 30d 2.58 > 14d 2.57 > 7d 2.54; hold 10 2.58 > 5 2.56 > 3 2.55; budget 0.25% 2.57 > 0.5% 2.55;
rebound exit no effect (2.566 vs 2.564). Pick's neighbours (strike 1-5%) span in-sample Sharpe 2.68-2.69: flat.
Grid medians: in-sample Sharpe 2.56, out-of-sample 2.27 (= baseline). 85/432 beat baseline in-sample Sharpe.

## Tails (tuned rule)
- 44 trades, win rate 25%. Trade P&L sum -2.8% of book (in-sample +0.2%, out-of-sample -3.0%); **without top 5: -12.2%**.
- **All 432 variants have a negative trade sum**: the put always costs money; any Sharpe gain is from few crash trades.
- Full-period maxDD unchanged (-10.98) for the pick; in-sample DD -6.99 to -5.83, out-of-sample -9.19 to -9.22.
- Worst 5 days summed: -22.1 vs -25.2 baseline. Worst month -3.9 vs -3.8 (no help).
- -20% gap scenario: puts held only 25% of days; when held, payoff +5.5% of book (cuts a -20% stack gap by about a quarter).

## Verdict: keep as lead (insurance), not adopted
Tuning lifts in-sample Sharpe 2.59 to 2.69 but out-of-sample CAGR drops 1.2 pts with Sharpe +0.08 and no drawdown gain.
The hedge loses money in every variant; it is crash insurance, held 25% of days, not an edge.
Best rule if insurance is wanted: after a QQQ close below -2.5% on the day, buy at ask next session a 14-day QQQ put
3% out of the money with 0.5% of book, hold 10 sessions, sell at bid; no rebound exit.
