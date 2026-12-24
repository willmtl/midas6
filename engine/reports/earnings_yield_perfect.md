# Perfecting the backend 3-Sharpe-target book (round-4 pick "p4") + 0.5 earnings yield: rerun and variants

Script: `backend/sharpe3_ey_perfect.py` (reuses `sharpe3_factors.py` with `repaired_avail_dates` + `price_basis.as_traded_close`,
then `sharpe3.py` up to round 4 for `w` = daily live stack and `p4`). Run date 2026-12-24.

## Setup
- Earnings yield = trailing-twelve-month net income / market cap at the as-traded price, from EDGAR filings already public
  (avail dates repaired: the fix that made the old OOS 2.62 uncitable). Universe: top N by 60-day median dollar volume, price > $5.
  10 bp per side on turnover. DB candles include delisted names; returns clipped at +-50%, missing returns after delisting count as 0
  (exit at last price, survivorship caveat; shorting borrow cost ignored).
- Overlay: earnings yield book scaled to 10% in-sample vol, added on top of p4 (or the stack) at weight k from {0, .25, .5, .75, 1},
  k picked on in-sample. Windows = the Sharpe-3 track's: in-sample 2020-03-03..2022, out-of-sample 2023+ (daily Sharpe).
- Grid: quantile cut (.1 / .2 / .33) x universe (500 / 1000 / 2000) x leg (long/short, long minus SPY) x rebalance (monthly,
  quarterly) = **36 variants**. Placebo: 100 shuffles of the earnings-yield ranks inside each snapshot.

## Rerun of the old cell (quintiles, top 1000, long/short, monthly)
p4 alone: in-sample 2.94, out-of-sample 2.55, minus 10 best days 2.12 (old run 2.95 / 2.53 / 2.10).
| book | all | in-sample | out-of-sample | OOS minus 10 best days | weekly OOS |
|---|---|---|---|---|---|
| p4 | 71.4 / 2.72 / -13.0 | 87.0 / 2.94 / -9.9 | 61.0 / 2.55 / -13.0 | 2.12 | 2.76 |
| p4 + 0.5 earnings yield | 74.1 / 2.82 / -12.9 | 91.3 / 3.05 / -10.8 | 62.7 / 2.64 / -12.9 | 2.23 | 2.85 |
| p4 + 1 earnings yield | 76.5 / 2.79 / -12.9 | 95.2 / 3.01 / -12.1 | 64.1 / 2.63 / -12.9 | 2.20 | 2.82 |
| stack | 44.9 / 2.36 / -11.0 | 53.6 / 2.57 / -7.3 | 38.9 / 2.20 / -11.0 | 1.71 | 2.20 |
| stack + 0.5 earnings yield | 47.1 / 2.44 / -10.9 | 57.1 / 2.65 / -7.4 | 40.3 / 2.29 / -10.9 | 1.81 | 2.28 |
The lead survives the avail-date fix: OOS 2.64 (old 2.62), minus 10 best days 2.23 (old 2.21), weekly 2.85 (old 2.79).
Placebo: real 2.64 vs shuffled median 2.42 / 95th 2.57, p 0.02.

Standalone the factor is weak: Sharpe in-sample 0.46, out-of-sample 0.26; by year 2020 -0.59, 2021 0.60, 2022 0.99, 2023 1.05,
**2024 -0.72**, 2025 0.13, 2026 0.40. The overlay gain comes from its negative correlation with p4 (-0.15) and the stack (-0.12),
not from its own return.

## Variants
- All 18 monthly long/short cells help: k 0.5-0.75, p4 out-of-sample 2.61-2.82 (vs 2.55), minus 10 best days 2.19-2.44. Plateau.
- Long minus SPY (long leg hedged with SPY): standalone in-sample Sharpe <= 0.12, overlay gain smaller (OOS 2.61-2.69). The short
  leg of expensive / loss-making names does the work.
- Quarterly rebalance: mostly k 0 on in-sample; one outlier cell (decile, top 2000, quarterly) has OOS 2.96 but in-sample k 0.5 and
  in-sample Sharpe 3.04, not the pick.
- In-sample pick (best p4 in-sample Sharpe): decile cut, top 500, long/short, monthly, k 0.75 picked (report uses k 0.5):
  p4 + 0.5: all 75.6 / 2.86 / -12.6, in-sample 95.2 / 3.13 / -10.6, out-of-sample 62.7 / 2.65 / -12.6, minus 10 best days 2.23,
  weekly 2.86; stack + 0.5: out-of-sample 40.3 / 2.28 / -10.8. Placebo p 0.04. Standalone out-of-sample only 0.22, 2023 0.13,
  2024 -0.41. Same out-of-sample as the old cell, so no reason to switch.

## Verdict: keep as lead (not adopted)
Exact best rule (unchanged): month-end, top 1000 by 60-day median dollar volume with price > $5, long the top quintile and short the
bottom quintile of point-in-time trailing net income / market cap, equal weight, 10 bp per side, scaled to 10% vol and added at
k 0.5 on top of p4.
Why not adopt: +0.09 out-of-sample Sharpe (+0.11 without the 10 best days) for running a ~400-name long/short book with short borrow
ignored; the factor alone lost in 2024 and earns ~0.3 Sharpe out of sample; it adds gross leverage rather than replacing anything.
Robust (plateau, placebo p 0.02, survives the avail fix), so it stays the cleanest diversifier lead on the Sharpe-3 track.
Blocked: borrow cost / hard-to-borrow names on the short leg (no borrow data on disk).
