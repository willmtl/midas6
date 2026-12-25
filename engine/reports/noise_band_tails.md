# Noise-band momentum: tails and top-day dependence (2026-12-24)

Script `engine/experiments/noise_band_tails.py` (run via `_run_cached.py`, uses `stack_gex_all.py`'s mix). Raw `noise_band_tails.txt`.
Live cost rerun: `noise_band_paper.py` -> `noise_band_paper.txt` (IBKR read-only QQQ quotes, 2026-06-01..2026-12-24).

## Live cost (IBKR quotes, 145 days, 192 sides)
- Intraday half spread median 0.22 bp, mean 0.26, p90 0.42; fill vs backtest 1m open median -0.07 bp. Cost is settled: well under the 1 bp the mix assumed.
- Live sample: sum +11.0% at real quotes, Sharpe 2.08, but **without its top 5 days -0.49%**. Worst month 2026-07 -3.6%.
- IBKR vs Polygon replication: corr 1.000 on 127 overlap days.

## Stand-alone tails, paper rule (hourly checks, 0.3 bp a side, Polygon QQQ 1m 2020-2026-11, 930 traded days)
- Mean +9.4 bp, **median -2.7 bp**, trimmed 5/5 +5.7 bp, Sharpe 1.96. This is a right-skewed trend-day strategy that loses on most days.
- Sum +87%; without top 5 +66% (Sh 1.67); without top 10 +53% (Sh 1.40); **without the top 5% of days -12%**.
- Worst day -3.38% (2020-03-23), worst month -3.90% (2026-07), best day +8.56% (2025-04-09), 67% of months positive.
- IS 2020-23 Sh 2.14 (+42.6% without top 5) | OOS 2024+ Sh 1.69 (+10.6% without top 5).
- By year, Sharpe: 2020 0.66, 2021 2.34, 2022 3.07, 2023 2.73, 2024 1.76, 2025 1.91, 2026 1.48. Positive every year.
- The 1 bp mix streams are weaker: OOS without top 5 is +0.9% (1x) and +1.0% (vol-target), so close to zero.

## In the full mix (baseline Sh 3.02, OOS 2.61, DD -9.7%), +0.3 weight, the stream's best days set to 0
| stream | top 0 | top 5 | top 10 | top 20 removed |
|---|---|---|---|---|
| paper rule 0.3 bp | 3.18 / OOS 2.73 | 3.17 / 2.72 | 3.12 / 2.67 | 3.06 / 2.65 |
| vol-target 1 bp | 3.18 / 2.74 | 3.08 / 2.58 | 3.02 / 2.55 | 2.94 / 2.44 |
| 1x 1 bp | 3.10 / 2.68 | 3.08 / 2.66 | 3.04 / 2.59 | 2.97 / 2.56 |

## Verdict: lead survives at the real 0.3 bp cost, as a mix diversifier only
- At the real cost, the paper rule still beats the baseline mix with its 20 best days removed (3.06 / OOS 2.65 vs 3.02 / 2.61).
  The reason is that its gains land on the mix's bad days (crash hedge, `noise_band.md`).
- At 1 bp, the vol-target version falls below baseline once its top 10-20 days are removed. Use the 1x hourly paper rule, not the vol-target one.
- It doesn't work stand-alone on typical days: median day negative, and it loses money without its top 5% of days. The live sample without its top 5 days is ~0.
- Next: keep rerunning `noise_band_paper.py` monthly. Adopt at 0.3 weight (1x) if live stays positive with fills ~0.3 bp. It is a crash-hedge sleeve; don't size it as an alpha source.

Note: this worktree's cache lacked the stack inputs (`swing_entry.csv` rebuilt with `backend/swing_dump.py`; `stack_cal_fill.csv`, `stack_equity.csv`,
`flagship_daily.csv`, `shell_shorts.csv`, `stack_vix13.csv`, `stack_nocal_grid.csv`, `swing_*` copied from other worktrees' caches). Baseline reproduces 3.02 / 2.61.
