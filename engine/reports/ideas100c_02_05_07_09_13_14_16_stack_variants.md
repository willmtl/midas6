# Ideas 2, 5, 7, 9, 13, 14, 16: put leg, put spread and calendar rules inside the live stack (2026-12-26)

Scripts:
- `engine/experiments/ideas100c/stack_var.py` rebuilds the live stack with one rule changed (VAR=ehalf, pull, wide, share,
  vixrb, stg, acal; `stack_patch.py` holds the put spread and calendar patches). QUOTE=15:50, THREADS=1, via `_run_cached.py`.
  VAR=base reproduces `n0102_stack_base.csv` byte for byte.
- `engine/experiments/ideas100c/n_putleg.py` swaps each stack into the main strategy (same swap as the baseline) and judges it.

Baseline: the main strategy (unlevered idle-capital-to-stack mix) at the main weights on the rerun live stack:
60.3 / 2.66 / -12.4; IS 2020-23 70.5 / 2.93; OOS 2024+ 48.1 / 2.29; without the top 10 days 49.9 / 2.39.
Goal: higher CAGR and Sharpe in IS, OOS and without the top 10 days. Strikes by delta, 15:50 quotes.

## Main strategy at the main weights

| idea | variant | CAGR / Sharpe / DD | IS | OOS | ex top 10 days | goal |
| --- | --- | --- | --- | --- | --- | --- |
| - | baseline | 60.3 / 2.66 / -12.4 | 70.5 / 2.93 | 48.1 / 2.29 | 49.9 / 2.39 | - |
| 2 | earnings window: 0.5x at 0.12 delta | 57.4 / 2.56 / -12.2 | 68.7 / 2.96 | 44.0 / 2.02 | 47.0 / 2.28 | FAIL all |
| 5 | delta by pullback depth (0.25 / 0.20 / 0.15) | 58.9 / 2.63 / -12.3 | 68.3 / 2.84 | 47.5 / 2.33 | 48.6 / 2.36 | FAIL all |
| 7 | wide-spread Friday put moved to Monday (> 4% of mid) | 56.8 / 2.50 / -12.3 | 63.6 / 2.62 | 48.5 / 2.33 | 46.6 / 2.22 | FAIL IS, ex-top10 |
| 7 gate | same, only > 10% of mid | 59.3 / 2.64 / -12.3 | 68.8 / 2.89 | 47.9 / 2.29 | 49.0 / 2.37 | FAIL all |
| 9 | delta by stack share (< 40%: 0.25, > 80%: 0.15) | 59.0 / 2.67 / -12.4 | 69.5 / 2.91 | 46.4 / 2.32 | 48.6 / 2.40 | FAIL all |
| 13 | put spread re-bought on a VIX crush | 59.2 / 2.60 / -12.4 | 69.3 / 2.85 | 47.1 / 2.24 | 48.7 / 2.32 | FAIL all |
| 14 | staged take profit (half at 2x, rest at 4x) | 59.1 / 2.59 / -12.7 | 68.6 / 2.84 | 47.7 / 2.24 | 48.6 / 2.32 | FAIL all |
| 16 | asymmetric double calendar, call side 0.10 | 61.7 / 2.70 / -12.7 | 73.5 / 3.01 | 47.5 / 2.26 | 51.1 / 2.43 | FAIL OOS |
| 16 gate | asymmetric double calendar, call side 0.125 | 61.4 / 2.70 / -12.8 | 72.4 / 2.98 | 48.2 / 2.29 | 50.9 / 2.43 | PASS (marginal) |

Daily difference vs the baseline (sum of daily return differences):

| variant | IS sum | OOS sum | without its 10 best diff days |
| --- | ---: | ---: | ---: |
| 2 earnings half size | -4.6% | -8.0% | -37.4% |
| 5 pullback delta | -4.9% | -1.5% | -24.5% |
| 7 wide spread (4%) | -15.5% | +0.6% | -33.6% |
| 7 gate (10%) | -3.9% | -0.5% | -14.0% |
| 9 stack share delta | -2.4% | -3.9% | -25.9% |
| 13 VIX-crush re-buy | -2.6% | -2.0% | -11.7% |
| 16 call side 0.10 | +6.8% | -1.1% | +1.0% |
| 16 call side 0.125 | +4.3% | +0.2% | -0.8% |

Stack alone (full / IS / OOS CAGR and Sharpe): base 37.0 / 1.75, IS 41.9 / 2.00, OOS 31.0 / 1.41; earnings half size
33.1 / 1.64 (OOS 27.5 / 1.21); asymmetric calendar 0.10 39.1 / 1.81, IS 46.7 / 2.17, OOS 29.9 / 1.34; asymmetric calendar
0.125 IS 45.1 / 2.12, OOS 31.5 / 1.43.

## Per idea

- **2, half size at 0.12 delta in the mega-cap earnings window:** 98 added sales. Every line is worse, mostly OOS (-4.1 CAGR,
  -0.27 Sharpe). The added weeks lose more than their credits (-37% once the 10 best diff days are dropped). Refuted.
- **5, put delta by pullback depth:** 0.25 delta on 80 sales, 0.20 on 108, 0.15 on 128. IS -2.2 / -0.09, OOS -0.6 / +0.04. Refuted.
- **7, wide-spread Friday put moved to Monday:** 52 Fridays moved (median Friday bid-ask 7.9% of mid). Missing the Friday
  sale hurt badly in 2022 (+41% vs +72%). Gate at > 10% of mid: 14 Fridays (fragile), still worse everywhere. Refuted.
- **9, put delta by the main strategy's stack share:** stack share median 76% (under 40% on 5% of days), so the rule is mostly
  "0.15 delta" (116 sales) and 0.25 only 6 times. IS -1.0, OOS -1.8 CAGR. Refuted.
- **13, put spread re-bought after a VIX crush (>= 20% under its 10-day high) instead of after a +3% rally:** 156 re-buy days
  vs 161; 8 take-profits vs 13. Worse everywhere (IS -1.2 / -0.08, OOS -1.0 / -0.05). Refuted.
- **14, staged take profit:** 39 half-sales, 13 full takes. No tail gain; IS -1.9 / -0.09, OOS -0.5 / -0.05, DD -12.7. Refuted.
- **16, asymmetric double calendar (put side 0.15, call side 0.10 |delta|):** IS +3.0 / +0.08 and ex-top10 +1.2 / +0.04, but OOS
  -0.6 / -0.03. Second (and last) setting, call side 0.125: passes all three lines, but only just:
  - OOS +0.1 CAGR, +0.00 Sharpe (rounded). The daily median difference is negative (-0.21 bp); the gain is IS (+4.3%) and is
    gone once its 10 best diff days are dropped (-0.8%). Drawdown is worse (-12.8 vs -12.4).
  - By year: +132 +24 +73 +86 +36 +77 +35 vs baseline +131 +23 +72 +82 +35 +81 +34 (2025 lower).
  - The call-side delta was picked after seeing the 0.10 result fail OOS.
  - **Verdict: weak lead, not adopted.** It touches every weekly calendar (many trades), but the edge lives in a few days and
    on one setting. Paper-follow alongside the live calendar if the user wants; no change to plan_live.
