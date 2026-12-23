# Best allocation across all positive techniques, static and by market regime (2026-12-23)

Script: `swing_wheel/best_mix_regime.py` (output `.cache/best_mix_regime.txt`).
Base: the no-margin stack, i.e. "A+3D take 4x, wait" + 4%-day sleeve + RSI(2) carve-out (from stack_rsi2_mix.py).
Overlays: the 17 combo_all_X excess streams, BTC 20d trend, and shell shorts (fee 20%). Each overlay's weight is charged 1.5%/yr over bills (margin).
Fitting: weights are fit on IS 2020-23 only with a 0.05-grid coordinate ascent (the image has no scipy), then scored on OOS 2024+.
Window: 2020-03..2026-12. Sharpe is the excess-over-BIL Sharpe. CAGR and maxDD use total return.
Regimes use the prior close:
- calm: QQQ > 200d and VIX < 20; stress: everything else.
- VIX bands: < 15, 15-25, > 25.

Columns are CAGR % / Sharpe / maxDD %, then the worst year % and worst month %.

| mix | all | IS 2020-23 | OOS 2024+ | worst yr / mo (all) | gross overlay |
|---|---|---|---|---|---|
| stack alone | 44.9/2.19/-11.0 | 46.7/2.42/-7.3 | 42.5/1.91/-9.2 | 4.7 / -5.1 | 0 |
| **base (stack + sleeve + RSI2), no margin** | 47.7/2.34/-10.0 | 52.6/2.58/-6.6 | **41.5/2.03/-8.8** | 4.5 / -3.8 | 0 |
| base + inverse-vol overlays | 51.5/2.42/-11.8 | 60.3/2.83/-6.7 | 40.7/1.90/-11.8 | 3.6 / -5.1 | 0.50 |
| IS-fit, no shells, cap .25 | 63.5/2.77/-13.5 | 83.7/3.49/-8.0 | 40.5/1.83/-13.5 | 1.4 / -6.0 | 1.00 |
| IS-fit, all, cap .25 | 69.9/2.95/-12.5 | 94.0/3.67/-8.5 | 43.0/1.95/-12.5 | 5.3 / -5.0 | 1.00 |
| IS-fit, no shells, cap .5 | 70.9/2.71/-15.7 | 103.4/3.57/-10.0 | 36.4/1.53/-15.7 | 2.4 / -5.7 | 1.50 |
| IS-fit, all, cap .5 | 79.2/2.93/-14.4 | 116.5/3.80/-10.2 | 40.2/1.70/-14.4 | 7.2 / -5.4 | 1.50 |
| IS-fit, all, cap 1 | 85.1/2.87/-15.9 | 132.8/3.82/-11.0 | 37.4/1.50/-15.9 | 7.5 / -5.8 | 1.95 |
| **regime calm/stress** | 77.0/3.16/-10.3 | 109.7/3.96/-10.3 | 42.0/2.00/-9.9 | 9.5 / -6.1 | calm 0.40, stress 1.50 |
| regime VIX 3 bands | 77.1/2.94/-15.4 | 114.8/4.13/-9.8 | 37.9/1.52/-15.4 | 4.1 / -10.6 | 1.10-1.50 |

What the IS fits pick:
- Static fits: CEF L/S (quintile and z<-1), ETF trend 126, ATM-offering small/21, BTC 20d trend 0.10-0.15, and shells 0.20-0.30.
- calm/stress regime fit: calm takes ATM .10 + BTC .10 + shells .20; stress takes CEF z<-1 .50, ETF trend 126 .45, CEF quintile .10, ATM .15, BTC .10 and shells .20.

Overlay Sharpe by regime (IS / OOS) shows why it fails:
- In stress, the CEF L/S legs went from 2.7/2.4 IS to -0.8/-1.2 OOS, and ETF trend 126 from 1.0 to -0.9. Those are exactly the legs the IS fit loads up on.
- Stable in both periods:
  - In stress: the base itself (3.0/4.0) and RSI(2) (1.1/3.3).
  - In calm: shells (1.3/1.5) and BTC 20d trend (1.0/0.7).

## Verdict
- **No overlay mix and no regime switch beats the no-margin base out of sample.**
  - The IS fits reach Sharpe 3.5-4.1 in IS but only 1.50-2.00 OOS, against 2.03 for the base, and they add 2-7 points of OOS drawdown.
  - This is the same result as stack_regime_alloc.md and combo_is_fit.md, now with every positive stream included.
- Best live allocation is still the base: stack + 4% sleeve (30%, funded from the stack) + RSI(2) 1/15 per ETF. It needs no margin.
- The only market-condition rule with support is the existing sleeve rule: 12% slots when calm, 3% when QQQ < 200d or VIX >= 20 (stack_mix_mr_btc.md).
- Lead, not tested out of sample: in calm only, shells .2 + BTC .1. It was read off the OOS table, so it is snooped and needs fresh data (2027) before use.
- Not checked: hysteresis on regime switches, monthly rather than daily regime labels, and transaction costs of switching overlay weights.

## Margin usage and liquidation risk (added 2026-12-23)
Shortcut model (in the script):
- Requirement = maintenance rate x notional. Rates: shorts (shells, ATM, VIX short) 100%, BTC 50%, other overlays 30%.
- The base is sized at its peak cash need of 1.20x NAV (stack_strategy.html sec 2), with a 25% requirement.
- Notionals stay fixed through the shock. Each overlay unit counts as 1x notional, so the L/S books are under-counted.
- IBKR house-margin increases: modelled as a crisis house case in liquidation_model.py (liquidation_risk.md, full model section).

Columns:
- gross: exposure / NAV.
- req: maintenance requirement as % of NAV.
- liq loss: the NAV loss that triggers liquidation.
- cover: equity / requirement after a -20% overnight QQQ gap.

| mix | max gross | req % NAV | liq loss | worst 1d / 5d / 21d (%) | cover after gap |
|---|---|---|---|---|---|
| **base (no margin)** | 1.20x | 30% | **70%** | -6.5 / -9.7 / -6.3 | **2.50x** |
| base + inv-vol overlays | 1.70x | 49% | 51% | -6.1 / -10.2 / -6.6 | 1.52x |
| IS-fit no shells cap .25 | 2.20x | 76% | 24% | -5.2 / -10.5 / -8.8 | 1.02x |
| IS-fit all cap .25 | 2.20x | 86% | 14% | -5.4 / -10.6 / -7.6 | 0.88x (liquidated) |
| IS-fit no shells cap .5 | 2.70x | 92% | 8% | -5.2 / -10.9 / -9.6 | 0.84x (liquidated) |
| IS-fit all cap .5 | 2.70x | 106% | none: already under | -5.9 / -11.1 / -9.1 | 0.72x |
| IS-fit no shells cap 1 | 2.75x | 94% | 6% | -5.2 / -10.9 / -9.8 | 0.83x |
| IS-fit all cap 1 | 3.15x | 123% | none: already under | -6.3 / -11.4 / -9.8 | 0.62x |
| regime calm/stress | 2.70x (stress) | 101% | none: already under | -5.5 / -10.0 / -10.1 | 0.76x |
| regime VIX 3 bands | 2.70x | 160% | none: already under | -10.0 / -11.2 / -13.2 | 0.47x |

- Every mix with overlay gross >= 1.0 either cannot open under Reg-T, or is liquidated by one -20% QQQ gap.
- The overlays barely hedge that gap. Their QQQ betas are near 0 (CEF L/S -0.01, ETF trend 126 -0.04, shells 0.04), BTC is 0.29 and VIX short 0.59.
- The base survives a -20% QQQ gap with 2.5x cover. It loses about 25%, and the liquidation point is a 70% NAV loss.
- The backtest's worst 5 days (-10 to -11%) hide this risk.
