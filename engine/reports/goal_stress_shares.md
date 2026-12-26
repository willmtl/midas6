# Borrow stress on the shares leg (4% rule), main strategy (2026-12-26)

Script `engine/experiments/swing_wheel/goal_stress_shares.py`, output `goal_stress_shares.txt`. Stress = share of liquid names with
IBorrowDesk fee >= 5%, z over 252 sessions; high = z > in-sample (< 2024) 80th percentile (15% of sessions); dip = IWM 20-session
return < in-sample 33rd percentile. Shares-leg trades filtered / sized at entry, 20-open cap re-applied, overlay weights refit
(main + VIX / VIX3M gate, goal_round6 harness).

## Per trade (170 trades, 2020-2026)
| group | n | median | p10 | win | IS / OOS median |
|---|---|---|---|---|---|
| all | 170 | +15.2% | -3.5% | 83% | +15.5% / +13.6% |
| stress high | 83 | +20.0% | +6.9% | 96% | +20.0% / **+4.4%** |
| stress not high | 87 | +9.4% | -6.8% | 70% | +4.3% / **+16.0%** |
| stress high + IWM dip | 35 | +20.0% | +4.7% | 97% | +20.0% / +7.3% |

In-sample gap (+20% vs +4%) flips out of sample (+4% vs +16%): the 2020 / 2022 stress spikes did the work in-sample.

## Main strategy (refit, compare with "all trades": Sharpe 2.92, OOS 2.67)
Skip when high 2.91 / OOS 2.67; only when high 2.84 / 2.49; x1.5 when high 2.92 / 2.68; x2 when high 2.91 / 2.65; x2 on high + dip
2.91 / 2.64; x0.5 when not high 2.89 / 2.60. Control (x1.5 every trade) 2.94 / 2.73 beats every stress rule.

## Verdict
No use on the 4% rule: in-sample edge reverses out of sample, no rule beats plain sizing. Borrow stress stays an index (IWM / QQQ) signal only.
