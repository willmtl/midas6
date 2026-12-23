# Best mix with margin allowed, liquidation not (2026-12-23)

Script: `swing_wheel/liquidation_safe_mix.py`, output `.cache/liquidation_safe_mix.txt`.
Constraint: equity / requirement >= 1 after a -40% overnight QQQ gap, and >= 1.5 after -20%. Weights are fit on IS 2020-23 only; base leverage is allowed as a candidate.
Shortcut: base gap loss = 1.25 x |gap|; other streams beta x gap; VIX short -100%; notionals fixed; Reg-T-style rates from liquidation_all.py.

| mix | all CAGR/Sharpe/maxDD | IS | OOS | cover -20% / -40% |
|---|---|---|---|---|
| base (no margin) | 47.7/2.34/-10.0 | 52.6/2.58/-6.6 | 41.5/2.03/-8.8 | 2.50x / 1.67x |
| base levered +0.25 | 60.4/2.33/-12.4 | 67.5/2.56/-8.2 | 51.6/2.01/-11.9 | 1.83x / 1.00x |
| base levered +0.50 / +1.00 | fails | | | 0.56x / 0.00x at -40% |
| IS-fit, liquidation-safe: atm short 0.05, btc 20d trend 0.05, shells 20% 0.10 | 55.8/2.66/-10.1 | 64.6/3.01/-6.2 | 45.1/2.19/-8.8 | 1.59x / 1.07x |

- The fit chose no base leverage (same weights with leverage disallowed).
- OOS: Sharpe 2.19 vs 2.03 and CAGR 45.1 vs 41.5, same max drawdown -8.8, worst month -3.8 both. A single 3-year OOS split.
- Squeeze check (arithmetic, QQQ flat): requirement 47.5% of NAV. Shorts +100% leaves equity 85% vs requirement 62.5% (1.36x). Shorts +200% leaves 70% vs 77.5% (0.90x): a margin call. So the short book must stay diversified so the whole book cannot triple.
- Base leverage +0.25 adds CAGR but no Sharpe, and it sits exactly at the -40% limit: not adopted.
- Not modelled: borrow recalls / buy-ins on shells and ATM names, real IBKR positions, skew.

## Looser limit: no call down to -30% or -25% (the user: -40% QQQ is unlikely)
QQQ's worst day is about -12% (2020-03-16); the 1987 S&P day was -20%. The -20% check (cover >= 1.5) stays.

| limit | IS-fit mix | OOS | cover -20% / limit |
|---|---|---|---|
| -30% | same: atm short 0.05, btc 0.05, shells 0.10 | 45.1/2.19/-8.8 | 1.59x / 1.33x |
| -25% | same | 45.1/2.19/-8.8 | 1.59x / 1.46x |

- The gap limit never binds: the IS Sharpe stops rising after these weights. Loosening it buys nothing.
- Base levered +0.25 passes (1.42x at -30%) but adds no Sharpe (OOS 2.01). Base +0.50 fails both limits (0.97x at -30%; at -25% 1.18x but under 1.5x at -20%).
