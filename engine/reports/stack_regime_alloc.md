# Allocation by market condition: stack, 4%-day sleeve, shell shorts (2026-12-22)

User goal: "find the perfect allocation between all our techniques depending on market condition, reach 3 sharpe".
Scripts: `swing_wheel/stack_regime.py` (`stack_regime.txt`), `swing_wheel/stack_regime_alloc.py` (`stack_regime_alloc.txt`).
Shells fee 20%. Leverage above 1 charged at T-bill + 1.5%; idle cash earns T-bill. Picked on IS 2020-23 only, judged on OOS 2024+.

## Where each leg earns (Sharpe IS / OOS; regime = prior day)

| regime | c0 (no calendar) | c3 half-spread | 4% sleeve (days with a trade) |
|---|---|---|---|
| VIX < 15 | 4.22 / 0.00 | 3.57 / 0.24 | 1.91 / -2.85 |
| VIX 15-20 | 1.28 / 1.68 | 1.53 / 1.36 | 2.70 / 1.93 |
| VIX 20-25 | 3.10 / 5.22 | 3.25 / 5.78 | - / 2.14 |
| VIX 25-30 | 1.13 / 7.12 | 1.19 / 7.23 | 1.13 / 1.30 |
| VIX > 30 | 4.01 / - | 4.02 / - | |
| QQQ > 200d | - / 1.68 | - / 1.65 | - / 1.12 |
| QQQ < 200d | 2.48 / 3.39 | 2.69 / 3.63 | 1.29 / 2.92 |

The stack earns most when VIX >= 20 or QQQ < 200d (high return, high vol). Low-VIX results flip between IS and OOS.

## Regime rules (stack size k and shell weight w per regime; best 3 on IS)

| stack | static k 1, w 0.3 (all / IS / OOS) | best IS rule | that rule: all / IS / OOS |
|---|---|---|---|
| c0 | 40.7/2.64/-7.7, IS 2.87, OOS 2.31 | VIX>=20: k 1 -> 0.5, w 0.2 | 28.4/2.54/-7.7, IS 3.00, OOS 2.04 |
| c0 | | QQQ<200d: k 0.75 -> 0.5, w 0.2 | 29.2/2.75/-6.0, IS 3.01, OOS 2.39 |
| c3 half | 42.8/2.67/-8.4, IS 2.92, OOS 2.32 | VIX>=20 / QQQ<200d, k -> 0.5 | OOS 2.18-2.35 |
| c3 mid | 45.3/2.80/-8.4, IS 3.00, OOS 2.52 | VIX>=20: k 1 -> 0.5, w 0.2 | 31.6/2.67/-8.7, IS 3.15, OOS 2.18 |
| c3 mid | | QQQ<200d: k 0.75 -> 0.5, w 0.2 | 32.5/2.90/-6.5, IS 3.15, OOS 2.57 |

Every IS pick halves the stack in the high-vol regime: IS Sharpe 3.0-3.15, OOS no better than static (-0.3 to +0.08), CAGR -8 to -14.
Vol targeting (stack sized to 10-18% trailing vol, 0.5-1.5x): all 2.50-2.73, OOS 2.17-2.50; no gain over static either.

## Verdict
- Regime / vol timing does not beat the static mix out of sample. Sharpe 3 is reached in IS only (fitted) - refuted as a live gain.
- Best realistic: static stack + sleeve + 30% shells. c0: 40.7 / 2.64 / -7.7 (OOS 2.31); c3 at half spread 42.8 / 2.67 (OOS 2.32);
  c3 at mid 45.3 / 2.80 (OOS 2.52) only with near-mid calendar fills.
- Not checked: regime weights for the sleeve's slot size; hysteresis on regime switches; by-year tails of the rules.
