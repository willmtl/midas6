# Ideas 415-425: robustness of the main (2026-12-27)

Script: `engine/experiments/ideas100d/n415_425_robust.py` (SEC env picks sections). Raw output: `ideas100d_415_425_raw.txt`.
Baseline: the main at weights w0 (dh.py), 60.3% CAGR / Sharpe 2.66 / max drawdown -12.4%; IS (2020-23) 70.5 / 2.93, OOS (2024+) 48.1 / 2.29,
without its top 10 days 49.9 / 2.39. Weights: shares 0.72, buyback 0.22, bull call 0.04, BTC sleeve gated 0.12, BTC sleeve 0.18,
BTC capitulation 0.40 (each overlay takes weight x its activity, the stack holds the rest; peak overlay use 0.98).
Stack alone: 36.2 / 2.01; IS 39.5 / 2.26; OOS 32.1 / 1.68. Main minus stack alone: IS +31.0 / +0.66, OOS +16.0 / +0.61, without top 10 days +21.3 / +0.70.
Deltas below are CAGR points / Sharpe.

## Verdicts

| idea | check | result | verdict |
|---|---|---|---|
| 415 | without 2020 | main ex-2020 52.3 / 2.50 vs stack alone 32.5 / 1.88 (2021-23: 56.6 / 2.71 vs 32.8 / 2.11). Refit with 2020 out of the fit window (same objective, no-margin check on every day): weights identical to w0. From-scratch fits (no w0 start): IS 2021-23 fit vs IS 2020-23 fit moves bull call 0.04 -> 0.08 and adds noise long 0.08, shares 0.72 -> 0.62; it does worse (IS -1.5 / -0.10, OOS -1.8 / -0.02) | **robust** (w0 is the optimum without 2020 too; the from-scratch optimizer is path-dependent, not the weights) |
| 416 | fit 2022-25, test 2020-21 | refit from w0 stays at w0. From-scratch 2022-25 fit (shares 0.60, buyback 0.26, noise long 0.08, bull call 0.06): test 2020-21 63.6 / 2.52 vs w0 63.8 / 2.63 vs stack alone 35.9 / 2.09 | **robust** (test Sharpe -0.11 vs w0, +0.43 vs stack alone) |
| 417 | 4-week block bootstrap, 5,000 draws | weekly Sharpe main 2.49 vs stack 2.17. 5th percentile: main Sharpe 1.95, CAGR 44.0%; stack alone 1.63, 26.9%. Main minus stack: Sharpe p5 -0.08 (main ahead in 90.8% of draws), CAGR p5 +12.0 points (ahead in 100%) | **robust** on CAGR; Sharpe edge 91% likely, not certain |
| 418 | shares-leg survivorship | Live leg universe is already point-in-time (top 100 by prior-year dollar volume, delisted names kept 63 sessions). Against an independent point-in-time top 100 by market cap (top100_pit.json), trades regenerated with the same pullback10 rules: 154 trades vs 165 in the regenerated live universe (116 shared). Cap universe vs regenerated control: full -0.7, IS -1.8 / -0.04, OOS +0.4 / -0.01, without top 10 -1.0 / -0.04. Simply dropping live trades outside the cap list: IS -2.4 / -0.09, OOS -0.3 / -0.04 | **robust** (well within 5 points; no re-base). Caveat: the regenerator matches 149 of 171 live trades; the regenerated control itself is IS -2.7 / OOS -0.8 vs the harness |
| 419 | buyback with point-in-time market cap | Cap = prior-session close x last SEC cover-page shares (dei, >= 10 days before filing). Computed for 372 of 513 live events (others keep the panel cap; no new SEC fetch). New/panel cap median 1.05 (p10 0.80, p90 1.36). Events 513 -> 510: 28 dropped (mean x -0.41%), 25 added (+0.97%). IS +5.7 / +0.15, OOS -0.3 / -0.01, without top 10 days +2.5 / +0.09, but the difference without its 10 best days is -1.5% | **robust** (no cut; the IS gain is 10 days of noise, not adopted) |
| 420 | one-session lag on overlay entries | Each vs a control rebuilt the same way. Shares (166 of 171 trades rebuilt): IS +0.3 / +0.02, OOS -1.9 / -0.08. **Buyback (day-2 open to close instead of day 1): full 49.8 / 2.29, IS -6.4 / -0.22, OOS -15.1 / -0.63, without top 10 -10.6 / -0.41** (day-1 mean +0.47%, day-2 -0.06%). **BTC legs (one more session late): IS -6.2 / -0.21, OOS -5.9 / -0.26.** All three lagged: **full 45.7 / 2.12, IS -12.2 / -0.41, OOS -22.3 / -0.97.** Bull call unchanged (entries from the stack's own chain) | **CUTS THE BASELINE, flagged**: the buyback and BTC edges are entry-day edges. A missed day costs ~10 (buyback) and ~6 (BTC) CAGR points. Live execution must hit the open the session after the filing and the BTC signal day; no tolerance for late entries |
| 421 | 2x all spreads and fees every day | Main 54.0 / 2.43: IS -6.3 / -0.21, OOS -6.3 / -0.27, without top 10 -5.9 / -0.25 (4.0 points/yr extra cost). Stack alone 2x 33.9 / 1.89. Main 2x vs stack alone 2x: IS +27.1 / +0.57, OOS +11.9 / +0.45 | main stays above the stack alone. **Cost sensitivity flagged: -6.3 CAGR / -0.2 to -0.27 Sharpe if costs double** (the stack's internal option fills are not doubled here) |
| 422 | by year and VIX tercile | Main beats the stack alone every year: 2020 +64.8, 2021 +7.9, 2022 +15.2, 2023 +52.0, 2024 +26.6, 2025 +13.3, 2026 +5.8 points. VIX terciles (prior close): < 16.9 +12.4 / +0.66 (main 22.3 / 1.16), 16.9-21.8 +23.1 / +0.77, >= 21.8 +43.2 / +0.64 | **robust** (no year below the stack alone). Note: in calm VIX < 16.9 the main is 22.3% / 1.16; the edge is concentrated in high-VIX days |
| 423 | each overlay without its 10 best | shares (126 kept trades): IS -0.7 / -0.01, OOS -0.8 / -0.02. buyback (513 events): IS -3.5 / -0.10, OOS -4.1 / -0.15. bull call (15 episodes): IS -5.7 / -0.11, OOS -1.6 / -0.02. BTC sleeve gated (47 episodes; 10 best = 263% of 220% summed): IS -9.5 / -0.16, OOS -3.3 / -0.10. BTC sleeve (47; 268% of 235%): IS -14.6 / -0.29, OOS -4.9 / -0.16. **BTC capitulation: only 3 episodes in total** (removing them = removing the leg): IS -4.7 / -0.00, OOS -3.5 / -0.13. Every variant still beats the stack alone in IS, OOS and without top 10 days | mixed. **Flagged: both BTC sleeves are carried by their 10 best episodes (the other 37 sum to a loss); BTC capitulation rests on 3 episodes (weight 0.40) = fragile; bull call on 15.** Shares and buyback are broad |
| 424 | real IBKR paper fills | no paper-trading fills on disk; the TWS link is the live account with a read-only API | **blocked** (needs an IBKR paper account run) |
| 425 | weights +-20% | one at a time: Sharpe within 0.1 of 2.66 in 100% (range 2.65-2.67; CAGR 58.9-61.8). 200 joint draws: 100% within 0.1, Sharpe p5/p50/p95 2.64 / 2.65 / 2.67, CAGR p5/p95 58.3 / 62.7%, OOS Sharpe p5 2.26 | **robust**. Note: w0 sits at peak use 0.98, so 41% of joint draws and shares x1.2 (1.12) / buyback x1.2 (1.02) exceed 100% capital on the peak day; size down, not up |

## What cuts the baseline (flagged)

- **420 entry lag**: buyback -10.6 CAGR without top 10 days (OOS -15.1 / -0.63); BTC legs -6 (IS -6.2, OOS -5.9); all three -12.2 IS / -22.3 OOS. The main's overlay CAGR depends on same-day execution.
- **421 doubled costs**: -6.3 CAGR / -0.21 to -0.27 Sharpe. Still above the stack alone by +27 IS / +12 OOS.
- **423 top-episode dependence**: removing the 10 best episodes of the BTC sleeve costs IS -14.6 / OOS -4.9; BTC sleeve gated IS -9.5 / OOS -3.3; BTC capitulation has 3 episodes in all (weight 0.40 on 3 events).
- **418 survivorship**: small (-0.7 points full vs the regenerated control; -2.4 IS if live trades outside the cap list are dropped). No re-base.

## Not cut

415, 416 (w0 is the refit answer with 2020 out and on 2022-25), 417 (CAGR edge over the stack alone at the 5th percentile +12 points), 419, 422, 425.

## Notes

- The first 415 run let the refit without 2020 take shares to 1.00 and buyback to 0.30 (peak use 1.34). That was only because
  fit2's no-margin check covered the fit window, so 2020's peak days fell out of the check. With the check on every day, the refit is w0.
- 418 regenerator: cached bars (dividend-adjusted columns), swing_scanner.scan 4% rule, pullback10 entry, exits.days; delisted names
  missing bars: FB_old, GOLD_old, PARA_old2 (live universe); ANT, FB_old, GPOR_old, LK, PBR-A, SKHY (cap list).
- 420 BTC control uses position x US-session BTC return (correlation 0.987-1.000 with the harness legs, summed return higher), so the
  BTC lag deltas are against that control, not the harness.
