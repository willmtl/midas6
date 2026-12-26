# Margin-only leads: can they add to the main strategy without margin? (2026-12-26)

Four leads beat the stack only with margin and get weight 0 in the no-margin main strategy:
- the SMH 0.20-delta weekly cash-secured put, only while SMH > 200-day (idea 6);
- ITB while the lumber PPI 3-month change is < 0 (idea 28);
- Cal-Maine Foods (CALM) while the BLS egg price 3-month change is > +20%, 45-day publication lag (idea 84);
- the BTC/ETH rotation by the 14-day ETH/BTC ratio, only while BTC > 50-day (idea 87).

Question: can any of them add CAGR **and** Sharpe to the main strategy with gross capital <= 100% every day? If not, what
would it take?

Scripts (all run in Docker, `deck-stack exec backend -- timeout 1500 env PYTHONPATH=/app python -W ignore <script>`):
- `engine/experiments/ideas100c/margin_leads_h.py`: the harness (funding, robustness, bootstrap, margin reference).
- `engine/experiments/ideas100c/margin_leads_macro.py`: ITB lumber and CALM eggs.
- `engine/experiments/ideas100c/margin_leads_crypto.py`: the crypto rotation.
- `engine/experiments/ideas100c/margin_leads_smh.py`: the SMH put and the put credit spread.
- `engine/experiments/ideas100c/margin_leads_fetch_smh.py`: SMH Friday 15:50 chains (new shared data, `chain_1550/SMH/days`).

Raw output: `engine/reports/ideas100c_margin_leads_raw.txt`.

## Verdict

| Lead | Verdict | Best no-margin variant | Full CAGR / Sharpe | IS | OOS | without top 10 days | Peak gross | Episodes |
|---|---|---|---|---|---|---|---|---|
| Main strategy (live weights, VIX gate) | baseline | - | 65.7 / 2.65 / -13.3 | 77.0 / 2.88 | 52.1 / 2.34 | 53.7 / 2.38 | 100% (wants 114% on 4 days, cut pro rata) | - |
| Brief baseline (fixed weights, no VIX gate) | baseline | - | 60.3 / 2.66 / -12.4 | 70.5 / 2.93 | 48.1 / 2.29 | 49.9 / 2.39 | 98% | - |
| SMH 0.20-delta weekly put, SMH > 200-day | **REFUTED without margin** (margin only, and even then fails lead-top10-out) | cash-secured put, 15% of the stack's idle T-bill capital (the only family passing IS, OOS and without-top-10) | 66.0 / 2.65 (+0.3 / +0.00) | 77.3 / 2.88 | 52.4 / 2.35 | 54.0 / 2.38 | 100% | 11 gate episodes, 292 cycles |
| ITB while lumber PPI falls | **REFUTED** | lumber < 0 and VIX calm, 15% from the stack headroom (in-sample pick) | 67.0 / 2.67 | 80.8 / 2.93 | **50.8 / 2.30** | 54.7 / 2.40 | 100% | 9 |
| CALM while egg prices jump | **FRAGILE (margin only)** | 15% from the stack's idle T-bill capital (in-sample pick) | 66.1 / 2.66 | 77.6 / 2.89 | 52.3 / **2.34** (tie) | 54.0 / 2.39 | 100% | 8 (6 signal episodes) |
| BTC/ETH rotation | **REFUTED as a rotation** (it is extra crypto beta) | 5% from all overlays pro rata | 67.6 / 2.70 / -12.7 | 79.4 / 2.91 | 53.7 / 2.39 | 55.5 / 2.43 | 100% | 56 |

No lead is PROVEN. PROVEN needs: higher CAGR and Sharpe than the baseline in IS 2020-23, OOS 2024+ and without the top
10 days; still higher after removing the lead's own 10 best difference days; peak gross <= 100%; >= 10 episodes.

## Method

**Baselines.** Both baselines are computed in the harness and use no margin.
- The main strategy: live weights from `plan_live.py`:
  - shares 86%, buyback 24%, bull call 4%;
  - BTC sleeve gated 20%, BTC sleeve 20%, BTC capitulation 44%;
  - every overlay x0.5 after a close with VIX/VIX3M > 1.05 (the gate is on 2.6% of days);
  - the stack holds the rest.
- On 4 days it wants 114%, and the live rule cuts it pro rata to 100%.
- The brief's numbers (60.3 / 2.66) are the older fixed weights with no VIX gate. Every in-sample-picked rule is rebuilt
  on that mix too, and judged against it.

**Funding sources.** The leg takes x% of equity on its active days. Each funding source is tested with its control: the
same cut, with the money held in T-bills.
- **Stack:** from the stack's slice. Uncapped, any day the overlays plus the leg want more than 100% cuts everything pro
  rata. That adds cut days, so it is margin-like and not allowed. **Stack capped** gives the leg only the headroom left.
- **Idle:** only the capital the stack already holds in T-bills. That happens on QQQ 5-day vol-guard days: 12% of days,
  median 47% of the stack slice.
- **BTC sleeves:** cut pro rata, 30 bp per cut.
- **All overlays:** cut pro rata, 10 bp per cut.
- **Each single overlay:** "which leg could it replace".
- **Permanent T-bill reserve.**

**Allowed variants.**
- No margin means post-cut gross <= 100%, and the leg adds no cut day beyond the main strategy's own 4.
- Sizes swept: 2 / 5 / 8 / 12 / 15%.

**In-sample pick.** The variant with the highest IS log growth among those with IS Sharpe >= the main's that use no margin.

**Robustness.**
- IS, OOS, and without the top 10 days of the mix.
- Lead-top10-out: replace the lead's own 10 best difference days with the baseline.
- By-year difference, episodes, and worst month.
- Stationary block bootstrap: mean block 20 days, 1000 paths.

**Margin reference.** The leg sits on top of a fully invested main strategy, borrowed at bills + 1%.

## ITB while the lumber PPI 3-month change < 0: REFUTED

**Leg alone** (per $1, excess over bills):
- IS +14.4 bp/day (Sharpe 1.04); OOS +0.8 bp/day (0.08).
- The stack it would displace earns more on the same days. Leg minus stack: IS +2.0, OOS **-7.1 bp/day**.

**Grid and pick.**
- 0 of 128 no-margin variants pass all four tests.
- In-sample pick: lumber < 0 and VIX calm, 15% from the stack headroom.
  - 67.0 / 2.67; IS 80.8 / 2.93.
  - OOS 50.8 / 2.30, which is **-1.3 CAGR / -0.04 Sharpe** vs the main.
  - Lead-top10-out 64.9 / 2.61.
  - 9 episodes. By-year difference: 2022 -4.0%, 2025 -3.8%, 2026 -1.0%.
  - Bootstrap: better CAGR and Sharpe on 64% of paths.

**Gate tightening.**
- Lumber < -5% and < -10% leave too few episodes.
- ITB > 200-day lifts the IS leg Sharpe to 2.05, but OOS turns negative (-1.6 bp/day).

**Margin reference.** Per 10% of margin: +1.7 CAGR and ~0 Sharpe full; OOS -0.04 CAGR / -0.03 Sharpe. DD -13.5%.

**What it would take.** The leg would need to out-earn the displaced stack by > 0 bp/day out of sample. It is -7.1 bp/day,
so there is nothing to fund it with. Drop.

## CALM while the egg price 3-month change > +20%: FRAGILE, margin only

**Leg alone:**
- IS +26.3 bp/day (Sharpe 1.92); OOS +22.8 bp/day (1.99). A real edge in both halves.
- But the stack earns 27.5 bp/day on the same IS days. Leg minus stack: IS **-1.2**, OOS +13.7 bp/day.
- So any variant funded from the stack ties in-sample.

**Best variants.**
- Stack capped 15%: full +1.2 CAGR / +0.05 Sharpe; IS -0.1 / +0.00; OOS +2.6 / +0.13; without top 10 days +1.2 / +0.06.
  - Lead-top10-out -0.7.
  - Only 6 signal episodes.
- In-sample pick, 15% from idle capital: 66.1 / 2.66; IS 77.6 / 2.89; OOS 52.3 / 2.34 (a tie).
  - Fails OOS and lead-top10-out. Bootstrap 75%.

**Grid and tightening.**
- 0 of 128 no-margin variants pass.
- Tightening (egg > +40%, CALM > 50-day) helps OOS but costs IS.

**Margin reference.** Margin 5-10% passes all four tests.
- Per 10% of margin: +1.54 CAGR / +0.04 Sharpe (IS +1.46 / +0.037, OOS +1.63 / +0.047).
- Max DD -12.9% (better than -13.3%). Peak gross 124%.
- At 20% margin it fails lead-top10-out.

**What it would take.**
- The leg must beat the stack on its own days. It loses by 1.2 bp/day IS.
- Or the main strategy must have idle capital in egg-spike months, and it rarely does: idle capital exists on 12% of days.
- So the lead only adds as extra gross of about 5-10%. Even then the evidence is 6 egg-spike episodes (needs >= 10).
- Keep it as a paper-trade / margin-only lead.

## BTC/ETH rotation by the 14-day ETH/BTC ratio, BTC > 50-day: REFUTED as a rotation

**Leg alone:**
- IS +65.9 bp/day (Sharpe 2.20); OOS +22.2 bp/day (1.04).
- 67% of its active days are shared with a BTC sleeve. The daily correlation with the sleeves' combined return is 0.79.

**Is it the rotation?**
- The ETH switch itself (rotation minus plain BTC, same days): IS +15.6, OOS **-1.2 bp/day**.
- Plain ETH under the same gate and funding beats the rotation at every size:

| Funding | Plain ETH | Rotation | Plain BTC |
|---|---|---|---|
| All overlays, 5% | +3.0 / +0.07 | +2.0 / +0.04 | +1.1 / +0.02 |
| Margin, 10% | +11.4 | +9.4 | +7.5 |

- The switch done inside the three BTC sleeves (no new capital): -3.8 CAGR / -0.25 Sharpe. Fails everywhere.

**Best balanced no-margin variant: 5% from all overlays pro rata.**
- 67.6 / 2.70 / -12.7; IS 79.4 / 2.91; OOS 53.7 / 2.39; without top 10 days 55.5 / 2.43.
- Fails **lead-top10-out** (65.5 / 2.62).
- 56 episodes, but only 18 positive, and the best one holds 47% of the gain.
- By-year difference: 2020 +3.2%, 2021 +6.6%, 2022 -3.7%, 2023 -0.9%, 2024 +0.4%, 2025 +1.3%, 2026 +1.3%.
- Bootstrap 80%.
- The same rule on the brief's mix: 61.9 / 2.69 vs 60.3 / 2.66 (IS 72.6 / 2.96, OOS 49.1 / 2.32). Also fails lead-top10-out.

**In-sample pick** (only while the BTC sleeves are flat, 15% from the stack headroom): IS 83.4 / 3.00, but OOS 49.9 / 2.19.
Fails.

**Grid.** 0 of 130 no-margin variants pass all four tests.

**Margin reference.** Per 10% of margin: +9.4 CAGR but -0.05 Sharpe; OOS Sharpe -0.09. DD -14.3%.

**What it would take.** Not more capital. The gain is crypto beta the main strategy already holds through three BTC
sleeves, and the ETH/BTC switch adds nothing out of sample. "Funded from overlays" really means "more crypto, less of
the other overlays".
- It would need the switch to earn > 0 bp/day OOS (it is -1.2).
- Or it would need to survive without its 10 best days (it falls 2 CAGR points below the main).
- Drop the rotation. Plain ETH instead of BTC inside the sleeves is a separate question (see the open items).

## SMH 0.20-delta weekly cash-secured put while SMH > 200-day: REFUTED without margin

**Data.** New shared data: SMH 15:50 option chains on the last session of each week, 2020-01 to 2026-12
(`engine/.cache/chain_1550/SMH/days/YYYYMMDD`, 365 weeks; fetched with 1 ThetaData thread). 362 weekly cycles built
(1 missing chain, 1 week with no 5-9 day expiry, 1 split inside a cycle dropped).

**Trade.**
- Sell the put nearest 0.20 |delta| (Black-Scholes, IV from the mid, spot from put-call parity), expiry 5-9 days (nearest 7).
- Fill at bid + 25% of the spread (bid and mid as checks). $0.65 per contract.
- Daily mark at end-of-day mids. Settle at intrinsic on the unadjusted close.
- The gate uses the prior close vs the 200-day average.
- Median short |delta| 0.20, median cushion 3.8%.

**Per cycle** (return on the cash secured):

| Period | Cycles | Mean | Median | Win rate | Worst |
|---|---|---|---|---|---|
| IS | 156 | +0.22% | +0.44% | 87% | -7.4% |
| OOS | 136 | +0.21% | +0.53% | 90% | -7.0% |

- By year: 2020 +15%, 2021 +11%, 2022 -3% (7 cycles), 2023 +12%, 2024 -0% (51 cycles), 2025 +16%, 2026 +13%.
- Fill sensitivity is small: summed IS/OOS is +32/+27% at the bid and +36/+31% at the mid, vs +34/+29% at bid + 25%.

**Leg alone** (per $1, excess over bills):
- IS +5.9 bp/day (Sharpe 1.37); OOS +4.0 bp/day (0.88). Active 80% of days, 11 episodes.
- The stack it displaces earns +9.3 / +7.4 bp/day on the same days.
- Leg minus stack: **IS -3.4, OOS -3.4 bp/day.**

**Gate tightening.** Every gate still loses to the stack (leg minus stack, IS / OOS bp/day):

| Gate | IS | OOS |
|---|---|---|
| SMH > 200-day and IV > 20-day realized vol | -0.8 | -5.6 |
| SMH > 5% above the 200-day | -3.5 | -4.0 |
| SMH > 200-day and VIX calm | -3.0 | -3.4 |
| No gate | -7.1 | -7.2 |

**Funding grid** (cash-secured put, vs the main strategy, 2-15%):
- **Stack capped:** CAGR -0.2 to -1.5, Sharpe +0.01 to +0.03. It cuts CAGR at every size. The T-bill control is worse
  (-1.3 at 5%, -3.9 at 15%), so the put beats cash but not the stack.
- **Idle T-bill capital:** +0.0 to +0.3 CAGR, Sharpe +0.00 to +0.01. It passes IS, OOS and without-top-10 at every size,
  but fails lead-top10-out (-0.1 to -0.6 CAGR). The idle capital exists on 12% of days only, so the ceiling is about
  +0.3 CAGR.
- **BTC sleeves, single BTC legs, or the BTC capitulation leg:** -1.3 to -11.5 CAGR. Strongly negative.
- 0 of 238 no-margin variants (put, spreads, all gates and funders) pass all four tests.

**Put credit spread instead.**
- Per $ of width, the 0.20/0.05 spread is embedded leverage. The leg earns IS +67.4, OOS +13.8 bp/day (Sharpe 1.13 / 0.24).
  - Worst cycle -93% of width. By year: 2022 -47%, 2024 -31%.
- Matched delta (as many spreads as one cash-secured put's delta, capital ~0.08 per put equivalent; 0.05 for the 0.10
  wing): IS +4.8, OOS +2.1 bp/day. Leg minus stack -4.5 / -5.3, worse than the plain put.
- Partial sizes of the matched spread (15 / 30 / 50 / 75 / 100% of a put equivalent): BTC-funded 100% gives +3.1 / +0.05
  and passes IS, OOS and without-top-10, but fails lead-top10-out (-1.6).
- **In-sample pick:** spread 0.20/0.05 per width, 15% from the BTC sleeves.
  - 70.8 / 2.50 / -16.6; IS 89.4 / 2.89; OOS 49.4 / **1.94**; without top 10 days 58.5 / 2.24.
  - Lead-top10-out 60.9. 31 episodes, 146 trades. Worst month -8.5%. By-year difference 2024 -7.4%.
  - Bootstrap: better on 33% of paths.
  - Same rule on the brief's mix: 65.2 / 2.41 vs 60.3 / 2.66. Fails all tests.
- **Maximin:** spread 0.20/0.05 per width, 5% of the stack headroom.
  - 70.6 / 2.56 / -15.3; IS 86.1 / 2.90; OOS 52.5 / 2.07; without top 10 days 58.2 / 2.29; lead-top10-out 66.3 / 2.45.
  - Higher CAGR, but Sharpe is lower in OOS and without top 10 days. DD -15.3% vs -13.3%. Worst month -10.9%.
  - 11 episodes, 7 positive; the best one holds 59% of the gain. By-year difference 2022 -3.4%, 2024 -6.8%.

**Margin reference** (the put on top of a fully invested main strategy, borrowed at bills + 1%):
- Per 10% of margin: +1.47 CAGR / +0.02 Sharpe (IS +1.77 / +0.03, OOS +1.13 / +0.00). DD -13.6%. Peak gross 114%.
- 5-10% passes IS, OOS and without-top-10, but lead-top10-out loses Sharpe (-0.01). From 20%, the OOS Sharpe falls.
- The matched-delta spread on margin: +1.07 CAGR / -0.01 Sharpe per 10%, OOS -0.03 Sharpe.

**What it would take.**
- The weekly put returns about 10-15% a year on cash. The stack it would displace returns more, by 3.4 bp/day (~8.5% a
  year) in both halves. No gate closes that gap.
- Without margin it can only use the idle T-bill capital (+0.3 CAGR at best, fails lead-top10-out).
- Or it needs an option structure whose leverage is the whole point (the per-width spread), and that loses Sharpe and DD.
- So the lead is margin-only. To be PROVEN it would need either a leg edge of > +3.4 bp/day over the stack, or an
  explicit margin allowance of 5-10%, and even then it is not robust to its own 10 best days. Drop from the no-margin plan.
