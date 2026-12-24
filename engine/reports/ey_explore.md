# Exploring the Sharpe-3 lead "p4 + 0.5 earnings yield" further: calendar bug found, earnings yield demoted, FCF yield takes its place (2026-12-24)

Scripts: `backend/ey_explore.py` (costs, legs, k plateau, value measures, report lag, stability), `backend/ey_explore_fcf.py`
(stability + placebo for FCF yield), `backend/ey_explore_diag2.py` (snapshot sizes). Raw output: `ey_explore.txt`,
`ey_explore_fcf.txt`; `ey_explore_oldcal.txt` = the same run on the old (buggy) calendar.
Base: p4 = Sharpe-3 round-4 pick, stack = live wheel stack ("take 4x, wait"). Quintile long/short, top 1000 by 60-day median
dollar volume, price > $5, monthly, overlay scaled to 10% in-sample vol, added at weight k. Two window splits: the track's
(in-sample 2020-03..2022 / out-of-sample 2023+) and the alternative (in-sample ..2023 / out-of-sample 2024+). Daily Sharpe.
p4 alone: track 2.94 / 2.55 (OOS without 10 best days 2.12); alternative 3.01 / 2.37 (1.78). Stack alone OOS 2.20 / 2.17.

## Bug found: weekend crypto rows in core_candle break the factor book
`core_candle` has weekend rows (crypto tickers). The month-end rebalance takes the last calendar row of the month, so whenever a
month ends on a weekend the "snapshot" has one ticker and the book holds **nothing for the next month** (16 of 82 months flat, a few more with 15-19 names; 30% of days had zero return).
Stock returns from Friday to Monday are also lost (NaN across the weekend row, then set to 0). Same loader as
`sharpe3_factors.py` (round 20: earnings yield, gross profitability, 12-1 momentum, composite) and `sharpe3_ey_perfect.py`, so the
earlier "p4 + 0.5 earnings yield" numbers (OOS 2.64, placebo p 0.02) were measured on a partly empty book.
Fix (in `ey_explore.py` only): keep dates with prices for > 500 tickers. After the fix every snapshot has 1000 names and
turnover is 5.2x gross per year (was 16.6x: the empty months forced full exits and re-entries).
Not fixed here: `sharpe3_factors.py` and the Sharpe-3 rounds that read `_eq_factor.csv`.

## 1. Costs (earnings yield, k 0.5; corrected calendar)
| case | factor alone IS / OOS (track) | p4 track IS / OOS / OOS without 10 best | p4 alternative OOS / without 10 best | stack track / alternative OOS |
|---|---|---|---|---|
| 10 bp, no borrow | 0.37 / -0.23 | 3.01 / 2.60 / 2.18 | 2.45 / 1.88 | 2.23 / 2.24 |
| 10 bp, general collateral 0.5%/yr | 0.35 / -0.25 | 3.00 / 2.59 / 2.18 | 2.45 / 1.87 | 2.22 / 2.24 |
| + hard-to-borrow 5%/yr on the least liquid third of shorts | 0.28 / -0.34 | 2.99 / 2.57 / 2.16 | 2.43 / 1.85 | 2.20 / 2.21 |
| every short at 5%/yr | 0.18 / -0.46 | 2.97 / 2.55 / 2.13 | 2.41 / 1.82 | 2.17 / 2.18 |
| 20 bp, every short at 5%/yr | 0.16 / -0.49 | 2.96 / 2.54 / 2.12 | 2.40 / 1.82 | - |
Costs barely move the blend (5 vs 20 bp: 0.01 Sharpe) because turnover is low; borrow costs at most 0.05. The problem is not cost:
on the corrected calendar **the earnings-yield factor loses money out of sample** (Sharpe -0.25 from 2023; by year
2020 -1.65, 2021 0.58, 2022 1.35, 2023 -0.65, 2024 -0.25, 2025 -0.88, 2026 0.20). The blend gain left (+0.04 Sharpe) is
pure variance reduction from its -0.18 correlation with p4, and it costs return: p4 OOS CAGR 61.0 -> 59.1, stack 38.9 -> 37.2.

## 2. Legs and the k plateau (10 bp, general collateral 0.5%)
- Long/short: p4 OOS 2.55 / 2.57 / 2.59 / 2.59 / 2.59 / 2.59 / 2.58 / 2.53 at k 0 / .1 / .25 / .4 / .5 / .6 / .75 / 1. Flat, tiny.
- Long only (top quintile, unhedged): hurts at every k (k 0.5: track OOS 2.48, alternative 2.31). It is just more equity beta (corr 0.48).
- Long minus the equal-weight universe: no gain (track OOS 2.55-2.56, alternative 2.37-2.40). The short leg of expensive or
  loss-making names is the only part that diversifies, as before.

## 3. Other value measures and the report lag (k 0.5, 10 bp, general collateral 0.5%; 5 measures x 3 lags = 15 variants)
| measure | factor alone IS / OOS | p4 track IS / OOS / without 10 best | p4 alternative OOS / without 10 best |
|---|---|---|---|
| earnings yield | 0.35 / -0.25 | 3.00 / 2.59 / 2.18 | 2.45 / 1.87 |
| **FCF yield** (in-sample best) | **0.74 / 0.18** | **3.09 / 2.66 / 2.26** | **2.48 / 1.92** |
| EBIT / enterprise value | 0.45 / -0.17 | 3.04 / 2.61 / 2.20 | 2.47 / 1.90 |
| book / price | 0.31 / -0.08 | 2.92 / 2.56 / 2.14 | 2.38 / 1.79 |
| composite of the four | 0.45 / -0.11 | 3.03 / 2.62 / 2.21 | 2.47 / 1.90 |
- Report lag: the base already uses the repaired filing date (lag < 10 days moved to period end + 45/90/120 days). Adding 30 or
  60 more days changes the blend by <= 0.02 Sharpe for every measure (FCF yield +60 days: 2.64 / 2.45), so no look-ahead edge.
- Coverage of the top-1000 universe: 86-92% for every measure.

## 4. Stability (k 0.5, 10 bp, general collateral 0.5% + hard-to-borrow 5% on the least liquid third)
| | FCF yield | earnings yield |
|---|---|---|
| rolling 12-month Sharpe gain vs p4: share > 0 / median | 0.59 / +0.08 | 0.49 / -0.01 |
| share > 0 by year: 2021-22 / 2023 / 2024 / 2025 / 2026 | 0.61 / 0.72 / 0.97 / **0.06** / 0.54 | 0.59 / 0.41 / 0.67 / **0.01** / 0.65 |
| p4 Sharpe by year, p4 -> blend: 2020 / 21 / 22 / 23 / 24 / 25 / 26 | 4.04->3.71, 2.13->2.41, 2.56->3.08, 3.78->3.73, 1.13->1.20, 2.38->2.28, 3.61->4.03 | 3.67, 2.32, 2.97, 3.50, 1.14, 2.33, 3.91 |
| monthly gain (pp) track OOS: n / sum / without top 5 / without top 10% / median | 48 / +1.5 / -11.4 / -9.8 / +0.02 | 48 / -5.3 / -14.8 / -13.4 / -0.19 |
| monthly gain (pp) alternative OOS | 36 / -0.0 / -11.8 / -9.1 / +0.01 | 36 / -3.0 / -11.9 / -9.6 / -0.13 |
| p4 track OOS (CAGR / Sharpe / maxDD, without 10 best days, without top 5 months) | 61.9 / 2.64 / -13.7, 2.24, 1.98 (p4: 61.1 / 2.55 / -13.0, 2.12, 1.87) | 59.1 / 2.58 / -13.3, 2.16, 1.92 |
| p4 alternative OOS | 62.2 / 2.46 / -13.7, 1.89, 1.62 (p4: 61.9 / 2.37 / -13.0, 1.77, 1.57) | 60.6 / 2.43 / -13.3, 1.85, 1.62 |
| stack track / alternative OOS | 39.6 / 2.28 / -10.4 ; 42.7 / 2.24 / -10.0 (stack 38.9 / 2.20 ; 42.5 / 2.17 / -9.2) | 37.2 / 2.20 ; 41.3 / 2.21 / -10.7 |
- Placebo (FCF-yield ranks shuffled inside each snapshot, 100x): p4 + 0.5 OOS 2023+ real 2.67 vs shuffled median 2.28 / 95th 2.46,
  p 0.00; 2024+ real 2.48 vs 2.10 / 2.32, p 0.00. A random long/short book of the same names hurts p4; the FCF ranking adds.

## Verdict
- **p4 + 0.5 earnings yield: demoted.** Its earlier result came from a partly empty book. On the corrected calendar the factor loses
  out of sample (-0.25), the blend gains +0.03-0.06 Sharpe through variance reduction only, and it lowers CAGR by ~1.5-2 points;
  without its 5 best months the out-of-sample monthly gain is -15 pp.
- **p4 + 0.5 FCF yield: new lead, replaces it.** In-sample pick out of 15 measure/lag variants; costs and borrow included;
  OOS 2.64 vs 2.55 (track) and 2.46 vs 2.37 (2024+), without 10 best days 2.24 vs 2.12 and 1.89 vs 1.77; robust to +30/+60 day
  lags; placebo p 0.00. Caveats: the gain is a diversifier, not a return source (OOS CAGR +0.3-0.8 point, maxDD -0.7 point worse);
  the monthly gain is negative without its top 5 months in both out-of-sample splits; 2025 lost (rolling gain positive in 6% of
  windows); factor alone OOS only 0.18. Not adoptable as a live sleeve until the Sharpe-3 track is rebuilt on the fixed calendar.
- Next: fix the calendar in `sharpe3_factors.py` and rerun the Sharpe-3 rounds that use `_eq_factor.csv` (round 20 onward);
  borrow data is still not on disk (hard-to-borrow modelled as 5%/yr on the least liquid third of shorts).
