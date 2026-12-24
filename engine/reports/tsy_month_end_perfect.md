# Treasury month-end overlay, perfected: tiny, cost-fragile, not adopted (2026-12-24)

Script: `engine/experiments/swing_wheel/sleeves_perfect.py tsy`. Raw output: `sleeves_perfect_tsy.txt`. Earlier: `tsy_month_end.md`.
Rule family: hold a bond ETF from k sessions before month end to j sessions into the next month, as an overlay on margin at bills.
Mix = live stack + 4%-day pullback swing sleeve + RSI(2) dip-buy sleeve: 47.66 / 2.52 / -9.97 | 52.56 / 2.68 / -6.57 | 41.54 / 2.30 / -8.85
(CAGR / Sharpe / maxDD: all | in-sample 2020-03..2023 | out-of-sample 2024+).

## Grid: 126 variants (IEI IEF TLT AGG LQD GOVT x k 1-7 x j 0-2), picked on pre-2020 + in-sample
- Pick: IEI, last 4 sessions, exit at month end. Alone Sharpe: pre-2020 0.94, in-sample 0.58, out-of-sample 0.27.
- Plateau by k (median Sharpe): k 1-2 negative or near 0 in every period; k 4-7 positive pre-2020 (0.7-0.8) and in-sample (0.1-0.6). No clear peak.
- The old rule (IEF last 3): alone 0.31 Sharpe; trades without top 5 -1.8 pt, without top 10% -6.0 pt.

## Picked rule (IEI last 4), tails and mix
- Per-trade (all | IS | OOS): n 82 sum +7.7, without top 5 +0.9, without top 10% -2.1, worst 5 -5.0 | n 46 +5.4, -1.4, -0.4 | n 36 +2.3, -2.0, -0.6.
- On the mix: + 0.5x 48.31 / 2.54 / -10.05 | 53.47 / 2.72 | 41.87 / 2.30; + 1x 48.94 / 2.55 / -10.13 | 54.36 / 2.74 | 42.19 / 2.30 / -8.46; + 2x 50.18 / 2.55; + 3x 2.52.
- 5 bp a side, alone: in-sample Sharpe 0.23, out-of-sample -0.18.

## Verdict: refuted as an adoption, kept only as a footnote.
+0.03 Sharpe on the mix, all of it in-sample; out-of-sample 2.30 = 2.30. Without its top 10% of trades it loses in every period, and 5 bp of cost makes it negative out-of-sample.
