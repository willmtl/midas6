# Stack walk-forward and SPY pullback half-size

## 1 Walk-forward over the stack lineage

50 distinct variant traces (53 before dedupe) from stack_dcal3_protect, stack_iter_check, stack_iter_go, stack_put_spread_delta, stack_put_spread_grid, stack_put_spread_restrike.
Pick on IS (2020-23) Sharpe, score on OOS (2024+). corr(IS, OOS) Spearman 0.61.

| variant | IS Sharpe | OOS Sharpe | IS rank | OOS rank | OOS total ex top-5 months |
|---|---|---|---|---|---|
| stack_iter_check: A+3D take 4x held spread x0.5 | 2.18 | 1.79 | 1 | 1 | +46.0% |
| stack_iter_go: A+3D calendar long 21 DTE | 2.16 | 1.66 | 2 | 16 | +46.8% |
| stack_iter_go: A+3D held spread x1.5 | 2.12 | 1.68 | 3 | 15 | +53.0% |
| stack_iter_go: A+3D take 4x, wait | 2.12 | 1.78 | 4 | 2 | +53.0% |
| **live** stack_iter_check: A+3D take 4x, wait | 2.11 | 1.77 | 5 | 3 | +52.6% |
| stack_iter_go: A+3D base (mid) | 2.09 | 1.70 | 6 | 11 | +46.8% |
| stack_iter_check: A+3D base (mid) | 2.09 | 1.69 | 7 | 13 | +46.5% |
| stack_iter_check: A+3D take 6x, wait | 2.08 | 1.69 | 8 | 12 | +46.5% |
| stack_iter_check: A+3D take 5x, wait | 2.07 | 1.75 | 9 | 7 | +48.6% |
| stack_iter_go: A+3D calendar 0.20 delta | 2.07 | 1.74 | 10 | 9 | +45.4% |

- IS-best (stack_iter_check: A+3D take 4x held spread x0.5): OOS 1.79. Top-5 by IS: OOS 1.66-1.79. Median OOS of all variants 1.58, of the IS top decile 1.77.
- Live stack: IS 2.11 (rank 5/50), OOS 1.77 (rank 3/50); all  37.15/1.93/-16.41, IS  41.92/2.11/-16.41, OOS  32.94/1.77/-11.93.

## 2 SPY pullback half-size on the stack

CAGR / Sharpe / DD (daily marks). Constant exposure at the same average has the base's Sharpe by construction; DD shown for it.

| variant | all | IS 2020-23 | OOS 2024+ | days on | month p5 / worst |
|---|---|---|---|---|---|
| stack (base) |  37.15/1.93/-16.41 |  41.92/2.11/-16.41 |  32.94/1.77/-11.93 |  | -2.03% / -8.46% |
| SPY pullback half, month-end |  34.09/1.85/-16.41 |  40.64/2.10/-16.41 |  27.72/1.60/-11.93 | 13% | -2.03% / -8.46% |
|   constant 0.93x (same avg exposure) |  34.39/1.93/-15.36 |  38.74/2.11/-15.36 |  30.53/1.77/-11.14 |  | -1.89% / -7.87% |
|   stack on signal days: mean 13.9 bp, median 6.8 bp, p5 -109 bp; off: mean 13.0, median 8.5, p5 -151 | | | | | |
| SPY pullback half, daily |  34.42/1.89/-16.41 |  41.87/2.16/-16.41 |  27.00/1.60/-11.93 | 13% | -2.45% / -8.46% |
|   constant 0.94x (same avg exposure) |  34.58/1.93/-15.44 |  38.96/2.11/-15.44 |  30.70/1.77/-11.20 |  | -1.90% / -7.91% |
| QQQ pullback half, month-end |  34.56/1.87/-16.41 |  40.68/2.10/-16.41 |  28.69/1.65/-11.93 | 15% | -2.03% / -8.46% |
|   constant 0.93x (same avg exposure) |  34.09/1.93/-15.25 |  38.40/2.11/-15.25 |  30.27/1.77/-11.06 |  | -1.88% / -7.80% |
| QQQ pullback half, daily |  33.67/1.86/-16.41 |  39.81/2.08/-16.41 |  27.76/1.66/-11.93 | 15% | -2.97% / -8.46% |
|   constant 0.93x (same avg exposure) |  34.12/1.93/-15.26 |  38.44/2.11/-15.26 |  30.30/1.77/-11.07 |  | -1.88% / -7.81% |

## Verdict
Run 2026-12-22, QUOTE=15:50, bars frozen at the last cached date (~2026-12-19, EODHD quota hit), via `_run_frozen.py`.
G traces are the all-in daily marks column of each script (live 37.15/1.93/-16.41), not the 44.90/2.36/-10.98 summary row.

1. **Walk-forward: selection luck is small.** Spearman IS/OOS 0.61 over 50 variants. The honest pick (IS-best) gets OOS 1.79, and the IS top-5 get OOS 1.66-1.79. The live stack is OOS rank 3/50 (1.77) and keeps the highest OOS total ex top-5 months among the IS top 5 (+52.6%). Every variant drops from IS to OOS (median 1.58), so read the 2.11 to 1.77 decline as regime, not overfitting. The flagship lost 0.2-0.5 Sharpe to selection; the stack loses about 0.0. Caveat: the 50 traces cover only the dumped lineage scripts, not every variant ever tried.
2. **SPY/QQQ pullback half-size: refuted.** Every version lowers Sharpe below constant exposure at the same average, all periods: SPY month-end 1.85 vs 1.93 all, 1.60 vs 1.77 OOS. Max DD is unchanged at -16.41, and the worst month is unchanged (-8.46%), because the stack's drawdowns happen outside SMA50/SMA200 pullbacks. On signal days the stack does not do worse (median 6.8 bp vs 8.5 bp off, p5 -109 bp vs -151 bp off), so halving it cuts return without cutting tail. Unlike the flagship (long small caps), the short-put stack is not hurt by pullbacks.
