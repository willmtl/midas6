# Best long-only combo, static vs regime-dependent weights (2026-12-25)

Goal: "best combo of all our positive techniques, best CAGR and Sharpe without shorting, options allowed, dynamic allocation
by market condition". Scripts: `engine/experiments/swing_wheel/combo_longonly_regime.py` (round 1),
`combo_longonly2.py` (round 2). Logs: `engine/.cache/combo_longonly_regime.log`, `combo_longonly2.log`.
Sharpe = excess of bills (BIL); CAGR / maxDD on total returns. IS 2020-03..2023, OOS 2024+, weights picked on IS only.

Out (they short): shell shorts (so Guarded Stack + Shells 2.90 does not qualify), short QQQ, ATM short, CEF / ETF-residual
long-short, ETF trend (long or short), FX carry, VIX short.

## Streams
| stream | full | IS | OOS | ex top 10 days |
|---|---|---|---|---|
| Guarded stack+swing (live stack + pullback10 swing sleeve 30%, vol5 > 35% halves it) | 42.3% / 2.56 / -11.0% | 2.70 | 2.40 | 2.29 |
| shares on swing entries (all swing names + 3%-day trades, 10% per trade, no trades after 2025-11) | 0.82 | 0.86 | 1.07 | -0.08 |
| RSI(2) ETF dip-buy | 0.92 | 0.76 | 1.12 | 0.44 |
| CEF long cheapest quintile | 0.50 | 0.56 | 0.44 | -0.08 |
IS corr to the guarded stack: shares sleeve -0.12, RSI(2) +0.09, CEF +0.33.

## Round 1: regime weights over 7 streams (stack+swing, RSI(2), CEF, QQQ, TLT, GLD, bills), 0.1 grid per regime
Regimes on the prior close: QQQ vs 200d average, QQQ 20d vol vs IS median. 0.2% cost per unit moved.
| | full | IS | OOS |
|---|---|---|---|
| static IS-best (50/50 stack+swing / RSI(2), scaled by bills) | 2.49 | 2.63 | 2.32 |
| trend x vol (4 regimes) | 2.46 | 2.69 | 2.23 |
| trend only | 2.48 | 2.65 | 2.30 |
| vol only | 2.44 | 2.65 | 2.18 |
Every regime fit gains in IS and loses OOS: overfit. None beats the vol5 guard alone (OOS 2.39).

## Round 2: shares on swing entries added, 0.05 grid, weights sum to 1
| | full CAGR / Sharpe / DD | IS | OOS | ex top 10 |
|---|---|---|---|---|
| **guarded stack+swing 65% + shares sleeve 10% + RSI(2) 25%** | 30.4% / 2.79 / -7.3% | 2.99 | 2.56 | 2.53 |
| same x1.5 (margin at bills + 0.5%) | 48.0% / 2.77 / -10.9% | 2.97 / -8.6% | 45.1% / 2.54 / -8.9% | 2.51 |
| guarded stack 90% + shares sleeve 10% x2 | 44.7% / 2.74 / -9.9% | 2.89 | 2.55 | 2.49 |
| IS-best, 20d vol-targeted | 2.49 | 2.67 | 2.27 | 2.20 |
The top 5 IS mixes all sit at shares 10%, RSI(2) 15-35% (OOS 2.53-2.59): a flat ridge, not a knife edge. Years: 2024 is the
weak year in every row (0.4). Vol targeting the mix hurts (-0.3 Sharpe): the vol5 > 35% guard is the one regime rule that holds.

## Verdict
Best long-only: guarded stack+swing 65% + shares on swing entries 10% + RSI(2) 25%, x1.5 for CAGR: 48% / 2.77 / -10.9%
(OOS 2.54). Beats the guarded stack alone (2.56 / OOS 2.40) on Sharpe and CAGR at the same DD. "Dynamic" = the vol5 guard
inside the stack; regime-switched weights do not survive OOS.
Risks: x1.5 is margin on a book that already sells options; the shares sleeve stream is top-day dependent alone (ex top 10
-0.08) and has no trades after 2025-11; stack equity is a splice of option backtests, needs the paper trade.

## Round 3: every positive long-only technique (`combo_longonly3.py`, log `engine/.cache/combo_longonly3.log`)
Added, all long-only: shares sleeve now through 2026-11 (max 53 open trades = 530% gross, mean 1.8), bull call spread
sleeve (30d long d0.85 / short d0.2 to expiry, chains to 2025-11), buyback day trade long-only (8-K authorization >= 5% of
market cap, cap >= $1B, buy next open / sell close, NOT hedged with SPY, 10 bp), noise-band QQQ long-only (hourly paper
rule, 0.3 bp, skip the day after a big move). The weekly double calendar (15:30 trade) is already inside the stack.

| stream | full | IS | OOS | ex top 10 days | IS corr to guarded stack |
|---|---|---|---|---|---|
| shares on swing entries | 0.86 | 0.86 | 1.25 | -0.00 | -0.12 |
| bull call spread sleeve | 0.66 (DD -78%) | 0.76 | 0.55 | -0.26 | +0.38 |
| buyback day trade long-only | 0.96 | 0.81 | 1.16 | 0.33 | -0.05 |
| noise-band long-only | 1.55 | 2.14 | 0.89 | 1.23 | +0.15 |

**Best: static guarded stack+swing 40% + shares sleeve 10% + buyback 10% + noise-band long-only 40%**
| | CAGR | Sharpe | maxDD | IS | OOS | ex top 10 days |
|---|---|---|---|---|---|---|
| x1 | 25.4% | 3.10 | -4.8% | 3.33 | 2.81 | 2.92 |
| x1.5 leverage | 39.8% | 3.08 | -7.2% | 3.31 | 2.79 | 2.89 |
By year: 2020 3.1, 2021 1.8, 2022 4.3, 2023 4.8, 2024 0.9, 2025 3.7, 2026 3.6. Bull call spread, RSI(2), CEF got 0.

Market condition, round 3 (weights per regime, or exposure scale per regime, IS fit): trend 200d, vol 20d, QQQ 10% off its
high, QQQ 5d < -3%. Best OOS 2.79 (vol scale, QQQ off-high scale) vs static 2.81; weight switching OOS 1.67-2.63. The only
market-condition rule kept is the vol5 > 35% guard inside the stack.

Caveats: noise band OOS 0.89 and 2026 0.5 (weakest leg, 40% weight); buyback edge sits in < $284M daily volume names
(capacity); intraday legs share no overnight capital, so the 40% noise-band slice could in practice be margin on the
stack; not paper traded.

## Round 4: 50% CAGR (`combo_longonly_cagr50.py`, log `engine/.cache/combo_longonly_cagr50.log`; streams saved to
`engine/.cache/combo_longonly3_S.parquet`, excess over bills + `bill` column)
Borrow at bills + 0.5%. Overlay = the full guarded stack+swing (100%) with the intraday legs (buyback, noise band) on top,
using day buying power, plus the shares sleeve on top (charged borrow); 0.5%/yr charged on every overlay weight.

| | CAGR | Sharpe | maxDD | IS CAGR / Sharpe | OOS CAGR / Sharpe / DD | ex top 10 |
|---|---|---|---|---|---|---|
| round 3 mix x1.5 | 39.8% | 3.08 | -7.2% | 43.3% / 3.31 | 35.5% / 2.79 / -6.7% | 2.89 |
| round 3 mix x2 | 55.7% | 3.07 | -9.5% | 60.9% / 3.29 | 49.3% / 2.77 / -8.9% | 2.88 |
| **overlay G 1 + shares 0.1 + buyback 0.1 + noise band 0.4** | **54.0%** | 2.96 | -11.3% | 57.2% / 3.24 | **50.1%** / 2.64 / -9.3% | 2.72 |
| overlay G 1 + shares 0.2 + buyback 0.1 + noise band 0.4 | 58.1% | 2.98 | -11.3% | 62.4% / 3.20 | 52.7% / 2.72 / -9.3% | 2.75 |
| overlay G 1 + shares 0.3 + buyback 0.2 + noise band 1.0 | 73.4% | 3.02 | -11.8% | 81.5% / 3.21 | 63.5% / 2.77 / -10.8% | 2.85 |
| IS-picked max IS CAGR with IS DD >= -12% (G 1.5, shares 0.3, buyback 0.2, noise band 1) | 104.7% | 3.03 | -16.9% | 115.1% / 3.29 | 92.0% / 2.72 / -14.6% | 2.82 |

Overlay G 1 + shares 0.2 + buyback 0.1 + noise band 0.4 by calendar year: 2020 +88%, 2021 +19%, 2022 +92%, 2023 +50%,
2024 +8%, 2025 +89%, 2026 +72%; worst 21 sessions -7.9%. The 50% is a CAGR, not every year: 2021 and 2024 are far below.
Recommended: overlay G 1 + shares 0.1 + buyback 0.1 + noise band 0.4 (only 0.1 overnight leverage; >= 50% full and OOS).
Risks: the overlay needs day margin for 0.5x intraday QQQ / small caps on top of a stack that already sells options;
noise band is the weakest OOS leg; shares sleeve peaks at 53 open trades; not paper traded.
- Full write-up of the 58.1% variant (overlay, shares 0.2): `docs/longonly_58cagr_strategy.md`.
