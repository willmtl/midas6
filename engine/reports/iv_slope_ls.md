# IV term-slope long-short (Vasquez 2017) — REFUTED

Script: `engine/experiments/swing_wheel/iv_slope_ls.py`. Sharpe-4 search, idea #5 from the subagent sweep.

97 stocks with cached EOD chains (`engine/.cache/chain_eod`, max 60 DTE), 84 months 2020-2026, median 68 names/month.
IV proxy = ATM straddle mid / (0.8 K sqrt(T)) at the expiries nearest 30 and 55 DTE (>= 14 days apart); slope = IV55 - IV30.
Monthly: long top slope quintile, short bottom quintile, equal weight, 10 bp/side, borrow 1%/yr. CAGR / Sharpe / maxDD.

| stream | all | IS 2020-23 | OOS 2024+ |
|---|---|---|---|
| slope L/S (paper direction) | -10.75 / -0.56 / -60.55 | -8.47 / -0.47 / -38.19 | -13.74 / -0.68 / -41.53 |
| reversed (S/L) | 0.42 / 0.11 / -31.21 | — | 3.07 / 0.25 / -29.92 |
| stack + 0.5x L/S | 38.25 / 1.91 / -18.53 | — | 33.06 / 1.58 / -16.10 |
| stack + 1x L/S | 30.89 / 1.29 / -34.03 | — | 23.10 / 0.95 / -28.99 |
| stack | 44.90 / 2.36 / -10.98 | 46.77 / 2.53 / -7.27 | 42.52 / 2.17 / -9.19 |

Corr to stack -0.09. Best 3 months = -51% of total (losses spread, not one tail).
Verdict: the published effect is negative here in both eras; the reverse is ~flat. Every blend lowers the stack's Sharpe.
Caveats: straddle-based IV proxy, 97 large caps only (Vasquez used the full cross-section with OptionMetrics IV).
