# US dollar effect on every technique (2026-12-26)

User: "check the dollar index and check it effect it has on everyone of our strategies". Script
`engine/experiments/dollar_effect.py`, full output `dollar_effect.txt`. Same streams and layout as `rates_effect.md`.

## Setup
- Streams: the main strategy (mix_sweep.md, IS Sharpe >= 3.1 weights; not the adopted VIX/VIX3M-gated refit of goal_round6), the
  stack, and every sleeve of `mix_unlevered.py`, long and short. Daily excess over DTB3, 2020-03-03 to 2026-12-24, 1714 days.
  IS = 2020-23, OOS = 2024+.
- Dollar: UUP (ETF on the ICE DXY futures; tradable, known at each close) for regimes and the gate. FRED DTWEXBGS (Fed broad
  dollar) is only a same-day cross-check, because FRED posts it about a week late.
- UUP by year: 2020 -7.0%, 2021 +5.6%, 2022 +7.8%, 2023 -3.6%, 2024 +7.7%, 2025 -8.9%, 2026 +12.5%.
- Regimes, known at the prior close: UUP 63-day change (< -2% / flat / > +2%), 20-day change (< -1% / flat / > +1%), above or
  below its 200-day mean. Each cell gives Sharpe, Sharpe without the bucket's 5 best days, median day, and the share of the
  stream's top-5% days against the share of days.

## Same day: a dollar-up day is a risk-off day (sensitivity only, not tradable)
Beta in bp of excess return per +1% UUP day (t-stat), IS / OOS:

| stream | beta | IS | OOS | UUP top-10% rise days, mean bp | top-10% fall days, mean bp |
|---|---|---|---|---|---|
| main strategy | -37 (t -6.9) | -49 | -16 | -14 | +68 |
| stack | -13 (t -2.9) | -14 | -10 | +4 | +36 |
| shares leg | -15 (t -5.6) | -20 | -5 | -3 | +23 |
| CEF discount buying | -38 (t -7.0) | -45 | -24 | -52 | +47 |
| BTC sleeves | -15 (t -2.0) | -26 | +5 | -10 | +23 |
| short VXX | -72 (t -5.8) | -92 | -36 | -73 | +56 |
| ATM short / short QQQ | +73 / +44 | | | +102 / +58 | -74 / -65 |
| FX carry | +24 (t +13.7) | +11 | +49 | +14 | -33 |

DTWEXBGS gives the same signs, larger per 1% (it moves less). Every long stream loses on dollar spikes and the shorts gain:
the dollar is a risk-off proxy here, the same thing VIX already measures. The beta is about a third as large OOS as IS
(2020-22 crash and bear dominate it).

## Regimes (prior close): the main strategy works in every dollar regime
| stream | UUP 63d falling | flat | rising | below 200d | above 200d |
|---|---|---|---|---|---|
| main strategy Sharpe / ex5 | 3.47 / 3.03 | 2.42 / 2.05 | 2.71 / 2.32 | 3.21 / 2.96 | 2.47 / 2.18 |
| stack | 2.42 / 1.90 | 2.31 / 1.95 | 2.38 / 2.00 | 2.76 / 2.48 | 2.05 / 1.75 |
| BTC sleeve | 1.81 / 1.04 | 1.14 / 0.55 | 0.40 / -0.76 | 1.42 / 0.93 | 0.80 / 0.17 |
| BTC capitulation | 1.54 / 0.66 | 0.61 / -0.28 | 0.01 / -0.93 | 1.21 / 0.64 | 0.07 / -0.62 |

- The main strategy's best bucket flips between halves: falling dollar IS 2.83 vs rising 3.49; OOS falling 4.15 vs rising 1.52.
  One path (2024 and 2026 dollar rallies were weak OOS years for the mix, 2025's fall a strong one), no stable rule.
- The stack is flat across dollar regimes (2.3-2.4 on the 63-day trend).
- BTC sleeves: falling-dollar bucket beats rising in both halves (BTC sleeve IS 2.15 vs 1.10, OOS 1.49 vs -0.66), but the
  rising bucket's IS Sharpe is still positive, so the pre-set gate rule never fires; ex-5 Sharpe in every bucket is near or
  below 0, so the BTC result rests on a few big days. Lead only (below).
- `-126` Sharpes in the IS/OOS split (bull call flat OOS, BTC capitulation flat OOS) are a near-zero-variance artifact: the
  sleeve was barely active on those days.

## Gate (bills in the worst IS trend bucket when its IS Sharpe < 0): rejected
- Main strategy, stack, BTC sleeves, noise long, short VXX: no IS bucket below 0, nothing to gate.
- Where it fires it breaks OOS or only trims losers: shares leg skipping falling-dollar days IS 0.75 -> 0.78, OOS 0.48 -> -1.89;
  buyback day trade OOS 0.98 -> 0.62; bull call OOS 0.45 -> -0.52. The few OOS gains are on streams with negative or ~0 Sharpe
  that the main strategy does not hold (ETF residual, short QQQ, RSI(2)).

## Verdict
No dollar gate. The dollar's same-day link is the risk-off factor the VIX/VIX3M overlay gate already covers; its trend does not
sort the main strategy's returns in a way that repeats IS to OOS. Lead: BTC sleeves x0.5 while UUP 63-day change > +2% (both
halves point the same way, untested as a rule; fit on 2020-23, read 2024+ once). 2026 is a +12.5% dollar year.

## Rerun after the bills fix (2026-12-26)
The script first subtracted DTB3 from streams that were already excess over bills (bills_fix_rescore.md). It is rerun without
that, and `dollar_effect.txt` is replaced. The leverage table below shows the new numbers. Regime and gate verdicts are unchanged.
The regime cells above are from the first run: streams that were already excess, such as RSI(2) and CEF, read about 0.1-0.2
Sharpe too low there.

## Follow-up: more leverage while the dollar falls? (2026-12-26)
User: "we could use more leverage if its going down no?". Main mix x L on days the UUP 63-day change is < -2% (prior close), 1x
otherwise; the borrowed part pays DTB3 + 1.5%. Fair comparison: constant leverage with the same average exposure (falling-dollar days
are 25% of days), and the mirror rule (L on rising-dollar days). Sharpe on excess over DTB3.

| rule | full CAGR / Sharpe / max DD | IS 2020-23 | OOS 2024+ | ex best 10 days Sharpe |
|---|---|---|---|---|
| 1x (main mix) | 67.9% / 2.83 / -12.5% | 77.8% / 3.02 | 55.9% / 2.56 | 2.56 |
| 1.5x on falling-dollar days | 81.0% / 2.82 / -13.7% | 88.0% / 2.93 | 72.5% / 2.67 | 2.55 |
| constant 1.13x | 77.8% / 2.82 / -14.1% | 89.9% / 3.01 | 63.4% / 2.55 | 2.55 |
| 1.5x on rising-dollar days | 82.5% / 2.72 / -17.6% | 100.6% / 2.98 | 61.5% / 2.36 | 2.44 |
| 2x on falling-dollar days | 94.8% / 2.75 / -15.6% | 98.3% / 2.79 | 90.3% / 2.68 | 2.48 |
| constant 1.25x | 88.3% / 2.81 / -15.7% | 102.7% / 3.00 | 71.2% / 2.55 | 2.54 |

- Full period: Sharpe equal to constant leverage (2.82 vs 2.82); the extra CAGR is just extra exposure.
- IS 2020-23 the dollar rule is worse than constant (2.93 vs 3.01); only 2024+ is better (2.67 vs 2.55), and 2024+ is the half
  where the falling-dollar pattern was seen, so it is not a clean out-of-sample read. Mostly 2025 (dollar -8.9%).
- Verdict: refuted as a leverage signal. If leverage is wanted, constant leverage does as well with no timing risk.
