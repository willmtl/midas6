# Classic growth / cyclical / safety rotation on the main strategy (2026-12-26)

Scripts: `engine/experiments/swing_wheel/goal_rotation.py` (overlay gate, idle collateral, hedge sleeve),
`goal_rotation_wheel.py` (wheel underlying by phase). Raw output: `goal_rotation.txt`, `goal_rotation_wheel.txt`.
- Phase from prior-close gauges, each ratio vs its 200-session mean: XLY/XLP, HYG/IEF, CPER/GLD. Safety = 2 of 3 weak;
  cyclical = not safety and IWM/QQQ strong; growth = the rest.

## 1. Wheel + monthly put spread on the phase's sector: refuted
Read at month-end: growth QQQ, cyclical XLF+XLI, safety XLP+XLV. Stitched returns, switching costs ignored (flatters it).

| | full CAGR / Sharpe | 2020-23 | 2024+ | ex best 10 Sharpe |
|---|---|---|---|---|
| rotation wheel + spread | 6.64 / 0.62 | 4.42 / 0.42 | 9.58 / 0.91 | 0.25 |
| QQQ wheel + spread | 28.90 / 1.93 | 33.00 / 2.05 | 23.80 / 1.78 | 1.59 |

- In "safety" days QQQ wheel + spread made +211.9% compounded vs +5.5% for XLP/XLV; "cyclical" days +20.8% vs -1.7%.
- The classic gauges do not time QQQ: safety phases (673 of 1715 days) were mostly good QQQ periods.

## 2-4. Overlay gate, idle collateral, hedge sleeve
Main 67.3 / 2.97 (IS 77.4 / 3.10, OOS 55.3 / 2.80, ex best 10 Sharpe 2.71). Goal / strict rules as goal_round6.
Phase share: growth 40%, cyclical 19%, safety 41% (safety 2020 66%, 2021 8%, 2022 88%, 2023 24%, 2024 22%, 2025 50%).

**2. Overlays x m on risk-off days (weights refit): all fail.**
- Safety x0: 75.6 / 2.85, IS 88.0 / 3.10, but OOS 60.8 / 2.52, ex10 2.59. The refit buys IS CAGR with bigger weights; OOS Sharpe drops.
- Single gauges (XLY/XLP, HYG/IEF, CPER/GLD) x0 or x0.5: OOS Sharpe 2.22-2.82, CAGR at or below main, none pass. CPER/GLD worst (OOS 39.3 / 2.22).
- On top of the VIX/VIX3M > 1.05 x0.5 candidate (69.2 / 2.99, OOS 57.4 / 2.84): + safety x0 / x0.5 gives OOS Sharpe 2.53 / 2.66, worse.

**3. Idle collateral (fraction f of equity) in the phase ETF: all fail on Sharpe.**
| f | rotation QQQ / cyclicals / TLT | rotation, safety = bills | control: always QQQ |
|---|---|---|---|
| 0.25 | 68.5 / 2.82, OOS 2.57 | 69.8 / 2.89, OOS 2.59 | 75.1 / 2.77, OOS 2.60 |
| 0.5 | 69.4 / 2.58 | 72.0 / 2.75 | 82.5 / 2.50 |
| 1.0 | 70.1 / 2.07, DD -26.8% | 75.9 / 2.40 | 95.8 / 2.06, DD -28.6% |
- Rotation loses 5-26 CAGR points to plain QQQ and gains little Sharpe: the timing adds nothing over beta. Extra beta on top of short puts lowers Sharpe.

**4. Hedge sleeve: TLT fails, GLD passes but the rotation gate adds nothing.**
- TLT 10-30% on safety days: 66.0-66.9 / 2.87-2.95, all below main.
- GLD on safety days: 10% 68.7 / 2.99 (strict pass, boot 74%), 20% 70.0 / 2.99, 30% 71.3 / 2.98.
- GLD always (control) is better at every size: 10% 69.6 / 3.00, OOS 58.5 / 2.87, ex10 2.74, DD -11.7%, strict pass, boot 76%;
  20% 71.7 / 3.00, OOS 61.7 / 2.88, DD -10.9% (goal pass, IS Sharpe 3.09).
- So the win is gold as a constant diversifier, not the rotation. Caveat: OOS 2024-26 is a gold bull market; not yet stacked with
  the VIX/VIX3M candidate nor checked by year / without the best episode. Lead, not adopted.

## Verdict
Classic rotation timing is refuted at every point it could reach the stack (underlying, overlay gate, collateral, hedge).
Only by-product: a constant 10-20% GLD sleeve (lead, needs a by-year and with-VIX-gate check).

## 5. Rotation on the shares leg (4% rule + 3%-day swing entries): refuted
Script `goal_rotation_shares.py`, output `goal_rotation_shares.txt`. Baseline = main + VIX/VIX3M > 1.05 overlays x0.5
(69.2 / 2.99, OOS 57.4 / 2.84). Each filter re-applies the 20-open cap and refits weights. Sector = today's SPDR sector.

- The 4% rule is a dip buyer: 150 of 171 trades enter on "safety" days (median +15.7%, win 85%). Growth-phase entries are the
  weakest (17 trades, median +4.7%, p10 -18.5%). So the classic phase is inverted for this leg.
- Defensive names are the weak trades (15, median +5.6%); cyclical names best (93, median +20.0%, mostly the +20% target).
- Sector / SPY above 200d: 61 trades, median +18.2%, p10 +1.9%, win 90% vs weak sectors 110, +13.2%, p10 -3.6%.

| filter | full | OOS | verdict |
|---|---|---|---|
| skip entries on safety days | 56.4 / 2.97 | 50.5 / 2.81 | fail |
| skip entries on cyclical days | 68.4 / 2.98 | 57.0 / 2.82 | fail |
| only growth days | 56.5 / 2.95 | 50.8 / 2.76 | fail |
| size x0.5 on safety days | 67.0 / 2.99 | 57.4 / 2.84 | fail |
| size x1.5 on safety days | 70.4 / 3.00 | 58.9 / 2.87 | goal pass, boot 57% |
| only phase-matched names | 57.2 / 2.95 | 51.2 / 2.75 | fail |
| safety days: skip growth + cyclical names | 57.8 / 2.97 | 52.0 / 2.80 | fail |
| only sector / SPY above 200d | 65.6 / 2.98 | 55.7 / 2.81 | fail (better trades, too few) |
| only sector / SPY below 200d | 64.3 / 2.99 | 54.9 / 2.85 | fail |
| control: size x1.5 on every trade | 70.4 / 3.01 | 59.0 / 2.89 | strict pass, boot 70% |

- The x1.5-on-safety pass is just a bigger shares leg: x1.5 on every trade does better. The refit puts the shares weight at
  0.72 x 1.5 = 1.08 vs 0.86 in the main; the weight bound of 1 was nearly binding. Lead: shares leg ~5.4% per trade
  instead of 4.3% (not checked by year / drop best trades; peak gross rises).
- Sector strength picks better trades (p10 +1.9% vs -3.6%) but filtering cuts trade count; as a size tilt (not a filter) it is untested.
