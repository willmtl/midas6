# vix_ts_switch: VIX / VIX3M term-structure switch for SPY / QQQ

A YouTube staple; searched for on the goal's suggestion. Rule: hold the next day when VIX closes below VIX3M (FRED VIXCLS / VXVCLS), else cash. Variants: a stricter ratio < 0.9, and the mirror (hold only in backwardation). 2 bp a switch. Price only, with cash at 0. 2008+, per era. Numbers: `vix_ts_switch.txt`.

The ratio is < 1 on 90% of days and < 0.9 on 54%.

| CAGR / Sharpe | 08-13 | 14-19 | 20-23 | 24+ |
|---|---|---|---|---|
| SPY buy and hold | 4.0 / 0.28 | 9.7 / 0.77 | 10.3 / 0.54 | 15.5 / 0.97 |
| SPY ratio < 1 | 5.9 / 0.44 | 6.1 / 0.59 | 10.1 / 0.65 | 10.9 / 0.92 |
| QQQ buy and hold | 9.4 / 0.49 | 15.9 / 0.97 | 17.8 / 0.74 | 18.0 / 0.86 |
| QQQ ratio < 1 | 12.5 / 0.78 | 11.2 / 0.82 | 14.2 / 0.70 | 10.0 / 0.62 |

- **It only wins in 08-13, i.e. 2008.** Since 2014 it costs 4-8 points of CAGR a year on QQQ, with no better Sharpe in 20-23 or 24+.
- **The 10% backwardation days are positive since 2014:** QQQ 3.6 / 2.9 / 6.7% CAGR while in the market only 7-9% of days. These are the V-bounce days the switch sits out, the same days the wheel's dip rule (RSI2, vix_stretch) buys.
- **The 0.9 cut-off is worse:** QQQ 24+ CAGR -2.6%.
- It cuts drawdown (SPY maxDD -32.7% vs -53.0%), but only through 2008.

**Verdict:** refuted as an edge. It's a crash filter that paid once (2008) and has cost return since. This agrees with the wheel-level wheel_vixts result (2026-12-14, refuted).

Caveats:
- FRED's VIX is the 16:15 close, which is used here as known at SPY's close.
- It isn't dividend-adjusted, and cash earns 0. T-bill interest would help the switch in 08-13 and 24+ by roughly the in-cash share × the rate, which isn't enough to change the verdict.
