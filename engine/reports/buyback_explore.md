# Share-count shrinker + low vol + large cap book, explored further: real inside its universe, not better than a low-vol ETF on the stack (2026-12-24)

Scripts: `backend/buyback_explore.py` (inputs: `buyback_explore_prep.py` for SEC net income frames + SPLV/USMV/SPY monthly from EODHD,
`buyback_explore_sic.py` for SEC SIC codes of all 3,810 panel CIKs). Raw output: `buyback_explore.txt`.
Lead being explored: `buyback_book_perfect.md`, the pick = shares down >2% year over year, low-vol half, largest third, about 51 names,
equal weight, held 3 months (in-sample 2010-23 15.1 / 1.06 / -24.0, out-of-sample 2024+ 16.0 / 1.28 / -8.5).
Same panel, costs (10 bp a side on turnover) and survivorship caveat (unmatched dead names drop out) as that report.
Numbers are CAGR % / Sharpe / maxDD %, monthly. "Control" = the same cuts (low-vol half, largest third) on all stocks, no shrink
filter (~240 names).

## 1. The missing control: the book vs SPY, SPLV, USMV, and the same cuts without the shrink filter
Alone, 2011-06..2023 | 2024+:
| sleeve | 2011-06..2023 | 2024+ |
|---|---|---|
| shrinker book (pick) | 14.1 / 1.00 / -24.0 | 16.0 / 1.28 / -8.5 |
| same cuts, no shrink filter | 11.4 / 0.84 / -22.1 | 11.7 / 1.03 / -7.9 |
| SPY | 12.6 / 0.89 / -23.9 | 15.3 / 1.24 / -7.8 |
| SPLV | 10.0 / 0.87 / -21.4 | 8.7 / 0.76 / -7.7 |
| USMV | 11.6 / 1.01 / -19.1 | 11.2 / 1.18 / -5.7 |

20% of the live stack replaced (correlation with the stack; all | in-sample 2020-03..2023 | out-of-sample 2024+).
Stack alone: 41.7 / 2.42 / -6.1 | 41.6 / 2.71 / -3.9 | 41.8 / 2.14 / -6.1.
| sleeve | corr | all | in-sample | out-of-sample |
|---|---|---|---|---|
| shrinker book (pick) | 0.05 | 37.7 / 2.61 / -5.1 | 38.1 / 2.90 / -2.7 | 37.3 / 2.29 / -5.1 |
| same cuts, no shrink filter | 0.07 | 36.6 / 2.54 / -5.1 | 36.8 / 2.78 / -3.2 | 36.2 / 2.26 / -5.1 |
| SPY | 0.27 | 36.9 / 2.47 / -4.9 | 37.3 / 2.76 / -3.0 | 36.3 / 2.17 / -4.9 |
| SPLV | -0.03 | 35.0 / 2.54 / -5.0 | 35.1 / 2.75 / -2.7 | 35.0 / 2.31 / -5.0 |
| USMV | 0.04 | 35.5 / 2.54 / -5.1 | 35.5 / 2.76 / -3.3 | 35.5 / 2.30 / -5.1 |
- Out of sample, a plain SPLV or USMV sleeve gives the same Sharpe gain (2.31 / 2.30 vs 2.29). The book's only edge is about
  +2 pts CAGR (37.3 vs 35.0-35.5). In-sample 2020-23 the book leads (2.90 vs 2.75), but that window is where the
  shrink rule's cut points were chosen (2010-23).
- SPY at 20% barely helps (out-of-sample 2.17): the gain comes from the low correlation of low-vol stocks, not from equity exposure.

## 2. Regressions (monthly raw returns; no T-bill series, so alpha includes the bill rate x (1 - sum of betas))
| model | 2011-06..2023 | 2024+ |
|---|---|---|
| book on SPY + SPLV | alpha +1.8%/yr, t 1.4; beta SPY 0.73, SPLV 0.28; R2 0.90 | +1.9%/yr, t 0.4; beta SPY 0.48, SPLV 0.65 |
| book on SPY + USMV | +1.0%/yr, t 0.7 | +1.6%/yr, t 0.3 |
| book minus control, on SPY | +2.5%/yr, t 2.5 | +2.6%/yr, t 1.0 |
Against investable low-vol ETFs the book has no significant alpha. Against its own universe (same cuts) the shrink filter
adds about 2.5%/yr, significant in-sample and the same size out of sample (33 months, not significant).

## 3. Robustness grid: 108 variants + 18 no-filter controls, picked on 2010-23
Shrink threshold (0, -1, -2, -3, -4, -6%) x holding (3 / 6 / 12 months, overlapping quarterly tranches) x sector neutral (no / yes,
SIC buckets, sector weights of the all-stock largest third) x earnings yield filter (none / earnings > 0 / top half by
earnings yield; last 10-K net income from SEC frames over market cap). One-month holding was not testable: the signal only
updates quarterly.
- In-sample pick: shrink < -3%, 3 months, sector neutral, no earnings filter, 38 names: in-sample 18.1 / 1.22 / -24.6,
  out-of-sample 16.7 / 1.23 / -6.9 (the plain pick: 16.0 / 1.28). On the stack at 20%: out-of-sample 2.25. It does not beat the plain pick.
- Plateau (median Sharpe in-sample / out-of-sample, and gain vs the matching control):
  - Threshold: -2% to -4% are flat (1.01-1.02 / 1.19-1.21; gain vs control +0.13 / +0.15 to +0.19). At 0% and -1% the out-of-sample
    gain is gone, and -6% is worse.
  - Holding: 3, 6 and 12 months are equal in-sample (1.00-1.03).
  - Sector neutral: small help (+0.04 in-sample, +0.08 out-of-sample).
  - Earnings yield: the top-half filter hurts (0.92 / 1.02, gain vs control ~0), and earnings > 0 is neutral. No combination with
    earnings yield helps.
- 88% of variants beat their no-filter control in-sample, and 70% do out of sample.
- Placebo: 200 random books of the same name count drawn from the no-filter pool give Sharpe median 0.90 (95th percentile 1.00)
  in-sample and 0.97 (1.22) out of sample. The pick (1.06 / 1.28) beats them with p = 0.01 in both.

## 4. Tails (never judge by the mean)
Months, as sum % / Sharpe: all | without the top 5 | without the top 10%:
| series | in-sample (165 months) | out-of-sample (33 months) |
|---|---|---|
| book | +209 / 1.06 \| +148 / 0.87 \| +70 / 0.48 | +43 / 1.28 \| +14 / 0.54 \| +24 / 0.84 |
| control | +171 / 0.89 \| +120 / 0.69 \| +43 / 0.29 | +32 / 1.03 \| +8 / 0.34 \| +17 / 0.62 |
| book minus control | +38 / 0.54 \| +10 / 0.21 \| -12 / -0.29 (median month +0.20) | +11 / 1.06 \| +1.5 / 0.22 \| +4 / 0.54 (median +0.39) |
| book minus SPY | +27 / 0.31 \| -4 / -0.06 \| -36 / -0.66 | -10 / -0.34 \| -29 / -1.51 \| -24 / -1.10 |

Book rebuilt without its best name-quarters:
| book | all | without the top 5 | without the top 10% |
|---|---|---|---|
| book, in-sample | 15.1 / 1.06 | 14.9 / 1.05 | 8.5 / 0.67 |
| book, out-of-sample | 16.0 / 1.28 | 14.0 / 1.12 | 5.1 / 0.46 |
| control, in-sample | 12.1 / 0.89 | 11.9 / 0.88 | 4.6 / 0.41 |
| control, out-of-sample | 11.7 / 1.03 | 11.0 / 0.98 | 1.0 / 0.14 |

By year, book minus control: +7.2, +11.2, -1.9, +8.1, -1.8, +4.5, +2.9, -0.5, +0.8, -4.4, -0.3, +9.2, +7.3, -0.8, +4.0, +4.8,
+3.1 (2010-2026 partial). The book beats the control in 11 of 17 years and SPY in only 7 of 17. It lags SPY in every strong
mega-cap year (2019, 2020, 2023, 2024, 2025).

## Verdict: keep as a lead, downgraded. Use USMV if a low-vol sleeve is wanted.
- The shrink filter is real inside its universe: placebo p = 0.01 in-sample and out-of-sample, a flat plateau from -2% to -4%,
  +2.5%/yr over the same cuts without the filter, and 11 of 17 years positive.
- It is not real against what can be bought: no significant alpha against SPY + SPLV or USMV.
- On the stack, a 20% SPLV or USMV sleeve gives the same out-of-sample Sharpe (2.30-2.31 vs 2.29). The book adds about 2 pts
  CAGR for running ~50 names quarterly.
- Without its top 10% of name-quarters it keeps out-of-sample Sharpe 0.46 (the control keeps only 0.14). Its edge sits in the
  right tail, like every equity book.
- Sector neutrality helps a little. Earnings yield does not. Holding longer changes nothing.
- What would move it: survivorship-free dead-name returns (bias is up for both book and control); a real T-bill series for alpha.
  The live question is not this book but whether to add a low-vol sleeve (USMV) to the stack at all, which trades about
  6 pts of CAGR for +0.12 to +0.16 Sharpe.
