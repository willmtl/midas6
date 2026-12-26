# Drawdown goal, round 1: lower drawdown at the main model's CAGR (2026-12-26)
Goal (user): reduce drawdown, not CAGR. Script `experiments/swing_wheel/goal_dd.py`, output `goal_dd.txt`. Main model = overlays x0.5
after VIX/VIX3M > 1.05 (goal_round6.md): 69.2% / 2.99 / -13.0%, IS DD -8.3%, OOS 57.4% / -13.0%, top-5 drawdowns avg -9.0%.

## Where the drawdowns come from (log loss peak -> trough)
| episode | depth | main losers |
|---|---|---|
| 2024-03-05 .. 04-23 | -13.0% | stack -5.5%, buyback day trades -3.8%, BTC sleeves -3.2% |
| 2021-01-11 .. 02-05 | -8.3% | BTC sleeves -6.8% |
| 2024-07-11 .. 07-25 | -8.1% | stack -8.7% |
| 2022-01-14 .. 01-27 | -8.1% | stack -5.7%, shares leg -1.9% |
| 2023-12-26 .. 2024-01-03 | -7.6% | stack -7.2% |
| 2020-03-04 .. 03-23 | -7.5% | shares leg -3.3%, bull call -2.5%, buyback -1.7% |
Buyback concentration: 267 of 373 trade days have one name, so 24% of equity sits in one small/mid stock MOO->MOC (worst day -2.2% of equity, 2024-03-05).

## Results
| candidate | full CAGR / Sharpe / DD | IS DD | OOS CAGR / DD | top-5 DD avg |
|---|---|---|---|---|
| main model | 69.2 / 2.99 / -13.0 | -8.3 | 57.4 / -13.0 | -9.0 |
| throttle x0 while own DD from 60d high > 10% | 69.5 / 3.00 / -10.1 | -8.3 | 57.9 / -10.1 | -8.5 |
| same on the buyback-capped book | 64.1 / 2.85 / -19.8 | -8.3 | 47.0 / -19.8 | -10.3 |
| buyback cap 12% per name (no refit) | 67.7 / 2.99 / -11.3 | -8.1 | 55.7 / -11.3 | -8.7 |
| buyback cap 4% per name | 65.7 / 2.93 / -11.6 | -8.1 | 53.7 / -11.6 | -8.7 |
| GLD 10% pro rata | 62.9 / 3.02 / -10.9 | -7.7 | 53.8 / -10.9 | -8.1 |
| at equal CAGR (scaled x k, borrow at bills + 1.5%): | | | | |
| buyback cap 12% x1.019 | 69.2 / 2.99 / -11.5 | -8.3 | 57.0 / -11.5 | -8.8 |
| GLD 10% x1.083 | 69.2 / 3.01 / -11.8 | -8.3 | 59.0 / -11.8 | -8.8 |
| buyback cap 12% + GLD 5% x1.059 | 69.2 / 3.00 / -10.9 | -8.3 | 57.7 / -10.9 | -8.7 |
| buyback cap 12% + GLD 10% x1.103 | 69.2 / 3.01 / -10.5 | -8.2 | 58.6 / -10.5 | -8.6 |

## Verdict
- Portfolio drawdown throttle: refuted. Knife-edge: 10% x0 wins only because it fired once (2024-04); 8% x0 or the same rule on a
  slightly different book gives -12% to -20% (sits flat, misses the rebound).
- Buyback cap 12% per name: adopt-worthy risk rule (concentration, not fitted to an episode; every cap 4-12% lowers the max DD).
  Costs 1.5 CAGR unlevered.
- Best at equal CAGR: buyback cap 12% + GLD 10% sleeve at 1.10x gross: DD -13.0 -> -10.5, OOS 58.6 / -10.5, Sharpe 3.01. Needs 10% margin.
  Without margin the goal is not met (cap alone 67.7 / -11.3).
- Caveats: most of the max-DD gain is one episode (2024-03); top-5 average improves only -9.0 -> -8.6; IS DD unchanged. GLD sleeve not
  checked by year. Same idea applies to the 1.25x margin version (not run yet).
