## Sharpe-3 round 33: turbulence gate on p4 (Kritzman-Li) (2026-12-24) — LEAD, new best OOS 2.88

Code: `backend/sharpe3_turbulence.py`. Turbulence = Mahalanobis distance of today's returns of 9 sector ETFs + TLT + GLD from their trailing 252d mean and covariance. "Hot" = turbulence above its trailing 252d quantile q, known at the close, applied to the next day's p4 return. On hot days p4 is held at weight g, otherwise 1. IS 2020-03-03..2022, OOS 2023+.

| q | hot days | gate 0: IS / OOS / OOS without 10 best | gate .5: IS / OOS / OOS without 10 best |
|---|---|---|---|
| none (p4) | | 2.95 / 2.53 / 2.10 | |
| .8 | 22% | 2.60 / 2.50 / 2.05 | 2.99 / 2.73 / 2.30 |
| .9 | 13% | 2.95 / 2.71 / 2.28 | **3.09** / 2.78 / 2.36 |
| .95 | 6% | 2.89 / 2.93 / 2.59 | 3.00 / 2.80 / 2.43 |

Picked on IS: q .9, gate .5 (IS 3.09). Every gate-.5 variant improves OOS (2.73-2.80), so the choice is not fragile.
- Why it works: p4's Sharpe on hot days is lower in both halves: IS 2.35 vs 3.20 on other days, OOS 2.09 vs 2.89. Turbulent days are more volatile and pay less per unit of risk.
- By year, gated vs p4: 2020 4.49 / 4.06, 2021 2.30 / 2.02, 2022 2.46 / 2.66, 2023 3.37 / 3.63, 2024 1.27 / 0.97, 2025 3.06 / 2.47, 2026 3.73 / 3.64. Better in 5 of 7 years.
- Not the same as volatility scaling: round 32 (scaling by p4's own trailing vol) lowered IS in every variant. The cross-asset unusualness signal is what carries the information.

With the earnings-yield blend (EY scaled to 10% IS vol, half weight):
| | IS | OOS | OOS without 10 best |
|---|---|---|---|
| p4 + .5 EY (previous best) | 3.07 | 2.62 | 2.20 |
| gated p4 + .5 EY | 3.22 | **2.88** | 2.47 |
| gate applied to the whole blend | 3.19 | 2.89 | 2.48 |

Verdict: lead, best honest OOS so far (2.88), still short of 3. Not tested yet: costs of the gate (it halves p4 on ~13% of days, roughly 30 switches a year; p4's turnover cost per switch not modeled), other turbulence universes, and the gate in the live stack. Next: model the switching cost, then paper-trade.

### Tradable version: QQQ hedge on hot days
Halving p4 daily is an upper bound: its option positions resize only at roll. Tradable stand-in: on hot days short QQQ for f x p4's trailing 63d beta to QQQ (median 0.44, corr 0.56), 2 bp per side on the QQQ traded.
| f | p4: IS / OOS / OOS without 10 best | + .5 EY: IS / OOS / OOS without 10 best |
|---|---|---|
| .5 | 3.01 / 2.66 / 2.24 | 3.11 / 2.75 / 2.34 |
| 1 | 3.03 / 2.69 / 2.27 | 3.12 / 2.78 / 2.37 |
Tradable best: p4 hedged with 1x beta of QQQ on hot days + .5 EY, OOS 2.78 (was 2.62); the gain survives at about 60% of the halving version.
