# Drawdown goal, round 2: rules fixed before running, no grid, no refit (2026-12-26)
Asked after the user's "are we overfitting now": rounds 1-7 and drawdown round 1 grid-searched the same 2020-2026 history. Here each
rule has one setting chosen for a reason, main weights unchanged, no margin. Script `experiments/swing_wheel/goal_dd2.py`, output `goal_dd2.txt`.

| rule | full CAGR / Sharpe / DD | IS CAGR / DD | OOS CAGR / DD | top-5 DD avg |
|---|---|---|---|---|
| main model | 69.2 / 2.99 / -13.0 | 79.0 / -8.3 | 57.4 / -13.0 | -9.0 |
| 1 buyback cap 12% per name | 67.7 / 2.99 / -11.3 | 77.6 / -8.1 | 55.7 / -11.3 | -8.7 |
| 2 BTC legs vol target 60% (30d) | 67.5 / 3.00 / -12.4 | 75.5 / -8.1 | 57.7 / -12.4 | -8.8 |
| 3 BTC sleeves gated + ungated <= 20% together | 61.1 / 3.05 / -12.9 | 67.6 / -8.1 | 53.0 / -12.9 | -8.9 |
| 4 all three | 58.7 / 3.06 / -10.7 | 64.6 / -8.1 | 51.5 / -10.7 | -8.3 |

Episodes: the buyback cap fixes 2024-03 (-13.0 -> -11.3) and 2020-03; the BTC rules fix 2021-01 (-8.3 -> -6.9 / -5.2); none touches
the stack-only episodes (2024-07, 2022-01, 2023-12). All three: CAGR lower in 6 of 7 years.

Verdict: no rule lowers drawdown without lowering CAGR at 1.0x gross. Each one trades CAGR for drawdown at about the same Sharpe
(3.00-3.06). Lower drawdown at equal CAGR is only possible by lightly levering a higher-Sharpe mix (round 1: buyback cap + GLD 10% at
1.10x = 69.2 / -10.5). Keep the buyback cap as a risk rule; stop searching for free drawdown on this history.
