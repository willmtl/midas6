# Positive results from the 100-ideas batch (2026-12-25)

Ideas: `engine/reports/new_ideas_2026-12-25.md`. Harness: `engine/experiments/ideas100/` (h.py: stack gates / sleeves;
puts.py: weekly put cycles). Baseline: live stack 44.90 CAGR / 2.36 Sharpe / -10.98 max DD daily (weekly 48.12 / 2.48 /
-10.44). Positive = higher CAGR and higher Sharpe than the stack, in both IS (2020-23) and OOS (2024+), surviving
dropped top days. Raw tables: `engine/reports/ideas100_*.md`.

| # | idea | result (CAGR / Sharpe / max DD) | vs stack | IS / OOS Sharpe | notes |
|---|---|---|---|---|---|
| 6 | SMH 0.20-delta weekly put, 25% extra on margin, only while SMH > 200-day | 51.49 / 2.56 / -10.98 (weekly) | 48.12 / 2.48 | 2.55 / 2.56 vs 2.43 / 2.54 | all 4 gates tried beat the stack; same risk via 1.07x stack gives no Sharpe gain; needs margin; **REFUTED without margin 2026-12-26** (leg earns 3.4 bp/day less than the stack it displaces, IS and OOS; [proof](../engine/reports/ideas100c_margin_leads_proof.md)) |
| 8 | NDX / XND index puts instead of QQQ (60/40 tax) | after-tax 33.69 vs 28.51 | +5.2 CAGR after tax | same | tax measurement only; XND liquidity unchecked |
| 87 | BTC/ETH sleeve (stronger by 14d ETH/BTC ratio), 10% on margin, only while BTC > 50-day | 55.93 / 2.67 / -10.62 | +11.0 CAGR, +0.31 Sharpe | 2.96 / 2.33 (stack 2.53 / 2.17); drop top 10 days 2.39 | every MA (50/100/200) x lookback (14/30/60) cell beats the stack; trend filter does most of it (plain BTC > 50d: 52.43/2.58); spot crypto before 2024, IBIT/ETHA now; [report](../engine/reports/ideas100_61_100b.md); **REFUTED as a rotation 2026-12-26**: the ETH switch earns -1.2 bp/day OOS, plain ETH beats it, best no-margin variant fails without its 10 best days ([proof](../engine/reports/ideas100c_margin_leads_proof.md)) |

Near-misses (real effect, not enough at the stack level):
- 1 open-interest wall strike: put Sharpe 1.59 vs 1.42 in both halves, beats 99th placebo; stack splice flat (2.49 vs 2.48).
- 28 inverted, ITB while lumber PPI 3m change < 0 (25% on margin over the stack): 51.87/2.45 vs 44.90/2.36, IS 2.68 vs 2.53, OOS Sharpe ties (2.17), positive every year. `ideas100_21_36.md`. **REFUTED without margin 2026-12-26** (leg minus stack OOS -7.1 bp/day, 0 of 128 no-margin variants pass).
- 84 eggs: CALM 25% on margin while BLS egg price 3m change > +20% (45-day lag): 48.31/2.45, IS 2.62, OOS 2.26, drop top 10 days 2.15; 6/6 episodes positive, best removed 2.40; n = 6, paper-trade first. **FRAGILE, margin only (2026-12-26)**: 0 of 128 no-margin variants pass (leg minus stack IS -1.2 bp/day); 5-10% margin passes all four tests (+1.54 CAGR / +0.04 Sharpe per 10%) but on 6 episodes.

## Against the main strategy, no margin (2026-12-26, `engine/reports/ideas100_mix_new.md`)
Main strategy = unlevered idle-capital-to-stack mix (`engine/reports/mix_sweep.md`): 67.3 / 2.97 / -12.5, OOS Sharpe 2.80.
Each lead added as an overlay that takes capital from the stack (no margin), weights refit on IS.

| Lead | Weight | Full CAGR / Sharpe / DD | OOS CAGR / Sharpe | Note |
|---|---|---|---|---|
| Egg price -> Cal-Maine (CALM) | 12% | 68.2 / 3.00 / -11.2 | 56.6 / 2.87 (main 55.3 / 2.80) | only lead that lifts the main strategy; drop top 10 days 2.74 vs 2.71; peak use 116% of equity; n = 6 |
| Crypto rotation (87) | 2% | 69.2 / 2.97 | 2.79 | redundant: main already holds three BTC sleeves |
| SMH put (6) | 0% | - | - | adds nothing without margin |
| Timing by "QQQ puts cheap" / "QQQ calm" | - | at best 69.4 / 2.95 | 2.76 | calm weeks are the stack's best weeks; moving capital out then costs more |

**Cal-Maine Foods (CALM)**: largest US egg producer (~20% of US eggs). Sells mostly at spot-linked prices, so earnings
jump when egg prices spike (bird-flu culls, 2022-23 and 2024-25). Rule: hold CALM while the BLS average egg price (FRED
APU0000708111) is up > 20% over 3 months, counted 45 days after month-end (publication lag). Risks: 6 episodes since 2020,
one stock, bird-flu driven, variable dividend (~1/3 of profit). Status: paper-trade first.

## Re-judged 2026-12-26 (`engine/reports/ideas100_rejudge.md`)
Main weights fixed, no margin on any day: none survive. CALM at any weight lowers IS Sharpe (its lift above needed 116% use).
Crypto 2% ties OOS Sharpe (2.79 vs 2.80) with a 42% bootstrap win. SMH and ITB get weight 0.

## Second batch (new ideas 2026-12-26): option-leg leads, not yet tested inside the stack

All on the Friday 0.20-delta QQQ weekly put, sold at the bid, bought back at the ask, cash-secured.

| lead | result | baseline | caveat |
|---|---|---|---|
| 1 Theta-per-day expiry picker: each Friday pick the 4-10 DTE expiry with the most premium per day | 9.49% / 1.93 / -7.3, IS 1.99, OOS 1.92, Sharpe without top 5 weeks 1.78 | always 7 DTE: 8.38% / 1.27 / -9.3, OOS 0.47 | gain is all out of sample; needs a stack test (`reports/ideas100b_01_expiry.md`) |
| 2 Sell the Friday put at 11:00 instead of 15:50 | 11.79% / 1.93, IS 3.77, OOS 0.63, Sharpe without top 5 weeks 1.79 | 15:50: 9.30% / 1.52, OOS 0.54 | 2020 carries much of the edge; only 332 Fridays with 5-minute chains (`reports/ideas100b_02_*.md`) |

Weak lead, too few events for a sleeve: core CPI below consensus is followed by VNQ +1.9% median over the next 5 days
in-sample (n 11) and +1.0% out of sample (n 12) (`reports/ideas100_unblocked_macro.md`).

## IBIT weekly covered call on the BTC sleeve (new idea 47, 2026-12-26)

While the main strategy holds its BTC sleeve, also sell a 0.20-delta weekly IBIT call. Buy it back when the sleeve exits.
- 30 calls, 2024-11 to 2026-12: median +48 bp per call, 97% winners, worst -55 bp; it also earned money in rally months.
- Main strategy with it: 68.7 / 3.02 / -12.5 vs 67.3 / 2.97. OOS 58.2 / 2.92 vs 55.3 / 2.80; without the top 10 days, 56.3 vs 55.0.
- Caveats: only 30 calls, all out of sample; no daily mark; assumes IBIT tracks spot BTC. Paper-trade before live.
- Report: `engine/reports/ideas100b_46_52_crypto.md`.

## Recheck on the rerun live stack (2026-12-26, `engine/reports/ideas100c_00_baseline_rechecks.md`)

New baseline: the main strategy with the rerun live stack at the main weights is 60.3 / 2.66 / -12.4 (IS 70.5 / 2.93, OOS 48.1 / 2.29,
without the top 10 days 49.9 / 2.39). That uses corrected T-bill returns; the earlier 63.2 / 2.77 figure used a stale combo cache with bills near 0.
- **IBIT weekly covered call on the BTC sleeve:** still positive, but only out of sample.
  - Main strategy with the call: 60.9 / 2.68 / -12.4.
  - OOS 49.3 / 2.34 (+1.1 CAGR / +0.05 Sharpe vs baseline); without the top 10 days +0.5 / +0.02.
  - IS is a tie (no IBIT options before 2024-11).
  - Calls: 19 per leg at the main weights; median +48 bp, 95% winners. Paper-trade lead.
- **Cal-Maine 12% when the BLS egg price is up more than 20% over 3 months:** does not survive without margin.
  - With the sleeve: 60.9 / 2.70 / -11.6; OOS +1.3 / +0.08; IS -0.1 CAGR.
  - Peak capital use is 110% (104% at 6%), so it needs margin.
  - Refit at no margin: worse everywhere.
- **New ideas from this round:**
  - None passes robustly. The VIX/VIX3M-gated 0.12-delta put passes at the 1.05 threshold, but on only 6 trades, and it breaks at 1.00.
  - Details: `engine/reports/ideas100c_67_03_stack_variants.md`.

## Ideas 100c batch 1-31 (2026-12-26, `engine/reports/ideas100c_02_05_07_09_13_14_16_stack_variants.md`)
- Asymmetric double calendar, call side 0.125 delta: 61.4 / 2.70 / -12.8 vs 60.3 / 2.66 / -12.4; IS +1.9 / +0.05, OOS +0.1 / +0.00,
  without the top 10 days +1.0 / +0.04. Marginal and fragile (-0.8% without its 10 best diff days, drawdown worse, second setting tried).
  Paper-trade only, do not switch live.

## Ideas 100c batch 68-100 (2026-12-26): all fragile, paper or monitor only
Deltas vs baseline 60.3 / 2.66 / -12.4, as IS / OOS / without top 10 days (CAGR / Sharpe). No margin (peak use <= 100%).
- **CALM + Vital Farms (VITL) 6% each while the egg gate is on, CALM out over its ex-dividend day (ideas 74 / 74c):** 62.5 / 2.75 / -11.6;
  +0.3/+0.01, +4.2/+0.20, +2.1/+0.09. Only 6 episodes; one VITL earnings run (2024-02..05) is most of the gain; +1.05% without the 10 best diff days.
  Report: `engine/reports/ideas100c_68_75_sleeve_rules.md`.
- **Wheel call at the QQQ open-interest wall (idea 99):** sell the strike with the largest prior-day call OI (at least 2x median) within
  0.15 delta of the target: 61.6 / 2.72 / -12.4; +1.7/+0.08, +0.8/+0.03, +1.2/+0.06; nearby settings pass too, but -5.7% without the 10
  best diff days. Use as a strike tie-break on paper. Report: `engine/reports/ideas100c_93_99_wheel_variants.md`.
- **Repo stress trim (idea 92):** overlays x0.5 while SOFR - IORB > 5 bp: 61.4 / 2.70; +1.6/+0.06, +0.3/+0.02, +1.0/+0.04 (10 bp and 15 bp
  pass smaller). The IS gain is the 4 days of 2020-03 only. Monitor as a second crash flag. Report: `engine/reports/ideas100c_72_78_100_signals.md`.

## Ideas 100d batch 326-374 (2026-12-27): two positives (buyback day-trade skips), rest fragile, paper
Deltas vs baseline 60.3 / 2.66 / -12.4, as IS / OOS / without top 10 days (CAGR / Sharpe). No margin.
- **Sigma trigger for the shares leg (idea 326):** signal day return >= 1.75 x 60-day sd and >= 2.5% instead of a flat 4%: 60.8 / 2.66 / -12.4;
  +0.2/-0.02, +0.6/+0.03, +0.1/+0.00 vs baseline (+0.9/+0.03, +0.6/+0.02, +0.7/+0.03 vs the like-for-like rebuilt base). 40 trades changed,
  -6.1% without its 10 best diff days, 1.5 / 2.25 sd negative. Fragile; paper only. Report: `engine/reports/ideas100d_326_338_signals.md`.
- **Stale-loser swap for the shares leg (idea 348, held > 5 sessions):** when all 20 slots are full and a new signal arms, sell the
  oldest position held > 5 sessions and below entry: 61.6 / 2.68 / -12.5; vs the same simulator with swaps off +1.3/+0.05, +0.6/+0.01,
  +0.9/+0.03 (vs baseline +0.5/-0.02, +2.0/+0.06, +0.7/+0.01: fails IS Sharpe). Only 11 swaps, most in the April 2020 rebound;
  the held > 10 version has 6 swaps. Fragile; paper only. Report: `engine/reports/ideas100d_348_354_slots.md`.
- **POSITIVE (concentrated) - buyback day trade: skip sector-driven gaps (idea 365):** skip the open-to-close buyback trade when the
  sector ETF (from SIC) gaps the same way and by >= 50% of the stock's own open gap: 61.2 / 2.68 / -12.4; +1.2/+0.03, +0.4/+0.01,
  +0.8/+0.02; 83 events skipped (IS 46, OOS 37); neighbours 30% (+1.8/+0.05, +1.6/+0.06, +1.6/+0.06) and 70% agree; random control
  -1.2/-1.5/-1.2 CAGR. Caveat: -6.2% without its own 10 best difference days (2020-03/04 and early 2022 carry it). Per trade the
  sector-explained gaps earn +0.00% OOS vs +0.48% for the rest. Paper first.
- **POSITIVE (best version) - skip sector-driven gaps or a 5-session run-up >= 8% (ideas 365 + 355):** 63.0 / 2.75 / -11.8;
  +4.5/+0.13, +0.6/+0.02, +2.2/+0.09; 137 events skipped (IS 73, OOS 64); -1.7% without its 10 best difference days; positive in
  6 of 7 years (2025 -1.9%); random control -1.2 OOS (4/20 seeds pass). Run-up skip alone fails OOS (-0.3). Paper first.
  Report: `engine/reports/ideas100d_355_365_buyback.md`.
- **FRAGILE - double calendar 1.5x on cycles opened while VIX/VIX3M > 1.05 (idea 373):** 60.5 / 2.67 / -12.4; +0.2/+0.01 in IS,
  OOS and without the top 10 days (1.25x +0.1, 2x +0.4/+0.02 agree), but only 6 gate cycles (2020 and 2025) and the gain is gone
  without its own best days (-0.3%). Paper only. The other stack-leg ideas 366-372 and 374 are killed (the monthly 2/8% put spread,
  the held-shares put spread, the 4x take profit and the ~7 DTE covered call all stay). Report: `engine/reports/ideas100d_366_374_stack.md`.

## Ideas 100d batch 375-381 (2026-12-27): BTC sleeves
- **378 Gate confirmation for the gated BTC sleeve (FRAGILE):** the QQQ 200-day gate switches only after 2 consecutive closes.
  Main strategy 60.4 / 2.67 / -12.4; IS +0.1 / +0.00, OOS +0.0 / +0.00, ex-top-10 +0.1 / +0.00. Rests on 2 avoided flips
  (+0.40% of equity, -0.04% without its 10 best diff days). Harmless as an execution rule; not an edge.
- **380 REALISM FLAG (cuts the baseline):** executing the BTC legs at IBIT closes (15:50 decision, weekend held) costs about
  **-1.5 OOS CAGR points and -0.05 OOS Sharpe**. Read the main strategy's BTC contribution that much lower live.
- Report: `engine/reports/ideas100d_375_381_btc_sleeves.md`.

## Ideas 100d batch 382-387 (2026-12-27): capital efficiency without margin
- **382 Funding order when overlays are busy (FRAGILE, fill-dependent):** keep the stack's spreads + calendars at full size
  until overlays use > 85% of equity, paying by cutting the wheel's puts. At mid fills 64.0 / 2.73 / -12.4; IS +3.6 / +0.09,
  OOS +3.6 / +0.05, ex-top-10 +3.3 / +0.08. At half-spread calendar fills IS +2.0 / +0.04, OOS +2.6 / +0.01, ex-top-10
  +2.1 / +0.03 (still passes, thin). At natural fills it fails. Adopt only after the IBKR combo paper test shows calendar
  fills near half the spread.
- **384 Shares-leg trades through 0.80-delta ~60 DTE calls (FRAGILE):** only when the call's bid-ask < 5% of mid
  (59 of 126 trades, 15 OOS), delta-matched, freed capital to the stack: 62.8 / 2.70 / -12.8; IS +2.2 / +0.02, OOS +2.8 / +0.06,
  ex-top-10 +1.7 / +0.03, but -4.9% of equity without its 10 best difference days. Embedded leverage plus crash convexity
  (2022, 2025). Paper only.
- **387 REALISM FLAG (cuts the baseline, tiny):** no bills on cash during the T+1 settlement lag costs about -0.3 OOS CAGR
  points, -0.01 OOS Sharpe.
- Report: `engine/reports/ideas100d_382_387_capital.md`.

## Ideas 100d batch 388-399 (2026-12-27): mix weights, gates and interactions
- **388 VIX/VIX3M gate on buyback + one BTC sleeve only (FRAGILE, noise-sized):** halve the buyback leg and either the gated
  BTC sleeve or the plain BTC sleeve on gate days (VIX/VIX3M > 1.05, 45 days). Results: 60.6 / 2.67 / -12.4; IS +0.5 / +0.02,
  OOS +0.0 / +0.00, ex-top-10 +0.3 / +0.01. Only 17 changed days, and the result turns negative (-0.8%) without its own 10
  best difference days. Not adopted. The all-overlays gate (idea 41) stays the reference.
- Everything else in 388-399 was refuted or no-op (`engine/reports/ideas100d_388_399_mix.md`).
- 399 shows the main weights' Sharpe bar of 3.1 sits on the CAGR/Sharpe frontier. For a higher CAGR at a small Sharpe cost,
  bar 3.0 gives 64.5 / 2.62 (IS +6.1 / -0.07, OOS +2.0 / -0.02, max use 98%). This is a trade-off, not a win.

## Margin-only leads proved without margin? (2026-12-26, `engine/reports/ideas100c_margin_leads_proof.md`)
None is PROVEN (better CAGR and Sharpe in IS, OOS, without top 10 days and without the lead's own 10 best days, peak gross <= 100%,
>= 10 episodes). Baseline: main strategy 65.7 / 2.65 / -13.3 (brief baseline 60.3 / 2.66).
- **SMH 0.20-delta weekly put (6): REFUTED without margin.** The put earns 3.4 bp/day less than the stack it displaces in both halves;
  only the idle T-bill capital adds (+0.3 CAGR, Sharpe +0.00, fails without its 10 best days). Put credit spreads at matched delta are
  worse; per-width spreads are embedded leverage (OOS Sharpe -0.27, DD -15.3%). Margin: +1.47 CAGR / +0.02 Sharpe per 10%, fails lead-top10-out.
- **ITB while lumber PPI falls (28): REFUTED.** Leg minus stack OOS -7.1 bp/day; in-sample pick OOS -1.3 CAGR / -0.04 Sharpe.
- **CALM while egg prices jump (84): FRAGILE, margin only.** No-margin best ties OOS Sharpe; 5-10% margin passes all tests, 6 episodes.
- **BTC/ETH rotation (87): REFUTED as a rotation.** It is extra crypto beta; best no-margin (5% from overlays) 67.6 / 2.70, fails without its 10 best days.

## Paper-only leads from the late-December studies (2026-12-29, `engine/reports/studies_2026-12-29.md`)
None is proven; none is in the live strategy.
- **QQQ morning lean, full long and half short, in the stack:** 41.5 / 2.24 to 44.4 / 2.33. Loses without its best 5% of days; the short side is modelled.
- **Skip the wheel's call when next-day SPY puts are cheap:** better in 2020-22 and 2023-25, worse Sharpe and drawdown in 2016-20. Not tested on 2026.
- **Buyback skip (8% run-up or sector-driven gap):** 67.0 to 69.8 on a main-model copy; beats 85% of random skips since 2024; gone without its 10 best days.
- **10 slots of 4% trades during a crash exit:** 47.9 / 2.30 to 48.9 / 2.33, three selloffs only.
