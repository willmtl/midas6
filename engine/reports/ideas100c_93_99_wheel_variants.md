# Ideas 93 and 99: QQQ wheel variants swapped into the main strategy (2026-12-26)

Scripts: `engine/experiments/ideas100c/stack_var.py` (VAR=tbill with TBK, VAR=oiwall with WALLK / WB) builds the stack variant;
`engine/experiments/ideas100c/n93_99_stack.py` swaps it into the main strategy (main weights, no refit, as `n57_badwk.py`) and judges
it against the rerun baseline. Docker via `deck-stack exec backend`. Option fills from chain_1550 (15:50 quotes).

Baseline (rerun main): 60.3 / 2.66 / -12.4; IS 2020-23 70.5 / 2.93; OOS 2024+ 48.1 / 2.29; without the top 10 days 49.9 / 2.39.
Base stack alone: 37.0 / 1.75 / -16.4.

| idea | rule | changed trades | full CAGR / Sharpe / DD | vs baseline IS / OOS / ex-top10 (CAGR, Sharpe) | diff without its 10 best diff days | verdict |
| --- | --- | ---: | --- | --- | ---: | --- |
| 93 | 3-month T-bill >= 0.5x the 0.20-delta 7-day put's annualised bid yield -> sell the 0.15 delta | 0 | = baseline | 0 | 0 | killed: never fires (T-bill max 5.3%, put yield min ~7.6%, median 18.5%) |
| 93b | same with 0.25x | 110 | 60.1 / 2.69 / -12.5 | -0.2/-0.01, -0.3/+0.07, -0.2/+0.03 | -16.7% | killed |
| 99 | covered call on assigned shares at the largest-OI strike, 0.10-0.30 delta band, OI >= 2x median | 48 | 61.8 / 2.46 / -18.1 | +6.4/-0.06, -3.9/-0.40, +0.8/-0.21 | -17.4% | killed (also confounded: the stack's call is ~0.50 delta, so this mostly sells further out) |
| **99n** | **OI wall within the stack call's delta +-0.15, OI >= 2x median** | **44 of 58 calls** | **61.6 / 2.72 / -12.4** | **+1.7/+0.08, +0.8/+0.03, +1.2/+0.06** | **-5.7%** | **passes, but fragile (below)** |
| 99n10 | band +-0.10 | 34 | 61.2 / 2.72 / -12.1 | +1.5/+0.07, +0.1/+0.04, +0.8/+0.06 | -6.4% | passes, OOS diff sum 0.00% |
| 99n3 | band +-0.15, OI >= 3x median | 34 | 61.6 / 2.73 / -12.4 | +1.8/+0.09, +0.6/+0.04, +1.2/+0.07 | -4.1% | passes |
| 99n15 | band +-0.15, OI >= 1.5x median | 48 | 61.6 / 2.72 / -12.5 | +1.5/+0.07, +0.8/+0.05, +1.1/+0.06 | -6.0% | passes |

Max capital use 98% in every row (no margin). Walls by year (99n): 2020 4, 2021 4, 2022 10, 2023 2, 2024 8, 2025 8, 2026 8.

## Notes
- **93:** the T-bill yield is never close to the put's yield, so the rule at 0.5x is a no-op. At 0.25x it moves 110 sales to the 0.15
  delta. That costs premium and gives no gain.
- **99 (wide band):** IS CAGR +6.4 comes with OOS -3.9 / -0.40 Sharpe and -18% drawdown. Farther strikes keep more upside in 2020-21
  and lose it when QQQ falls. Not a wall effect.
- **99 near wall:** all four neighbouring settings pass on IS, OOS and without the top 10 days, so this is not a single lucky setting.
  But the summed daily diff vs the baseline turns negative (-4.1% to -6.4%) once its 10 best diff days are removed. The gain comes from
  a few calls where the wall strike kept QQQ upside, not from a steady edge. OOS gain is small (+0.1 to +0.8 CAGR).
  Verdict: **positive but fragile**. Paper-trade it as a strike tie-break (the OI wall within +-0.15 delta of the normal call), and do
  not switch live on this evidence.
