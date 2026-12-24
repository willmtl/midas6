# Noise-band momentum: skip the day after a big move (2026-12-24)

Script: `engine/experiments/noise_band_skipbig.py`, output `noise_band_skipbig.txt`.
Rule: paper rules with hourly checks at 0.3 bp a side (the real IBKR quote cost), Polygon 1m bars 2020-2026-11. IS is 2020-23, OOS is 2024+.
Filter: skip the day when the prior day's |close/prev close - 1| is above the IS quantile. Two units: band units (move / 14-day band half-width) and 60-day z (move / 60-day log-return std).

## Results (QQQ, skipped days held flat at 0)
| variant | Sharpe all | IS | OOS | sum % | OOS sum % | OOS without top 5 % |
|---|---|---|---|---|---|---|
| no filter | 1.43 | 1.59 | 1.22 | 87.2 | 30.6 | 10.6 |
| skip top 30% (band units) | 1.93 | 2.15 | 1.66 | 100.2 | 38.2 | 18.2 |
| skip top 20% | 2.00 | 2.27 | 1.64 | 109.2 | 39.0 | 18.9 |
| skip top 10% | 1.84 | 2.16 | 1.41 | 105.6 | 33.9 | 13.8 |
| vol target only (2% daily, max 4x) | 1.45 | 1.62 | 1.23 | 136.9 | 52.1 | 19.6 |
| vol target + skip top 20% | 1.89 | 2.10 | 1.65 | 163.5 | 66.5 | 34.0 |

- It is not volatility timing. Vol-target sizing alone leaves Sharpe at 1.45. The skip flag correlates only 0.11 with 14-day vol rank. Total return goes up when the skipped days are held flat, which means those days lose money: mean -6.5 bp at skip top 20%, IS -6.9 and OOS -6.0.
- Tails: OOS without the top 5 days almost doubles (10.6% to 18.2-18.9%). Monthly gains at skip top 20% (dropped-day series): IS without top 5 months 1.6 pp, OOS 1.5 pp. The result still leans on a few months.
- Placebo (1000 random skips of the same share): p 0.000.
- By year (Sharpe, no filter to skip top 20%): 2020 0.49 to 1.29, 2021 1.69 to 1.57, 2022 2.36 to 4.44, 2023 1.99 to 2.69, 2024 1.30 to 2.94, 2025 1.32 to 1.42. Better in 5 of 6 years.
- The 60-day z unit works less well. At skip top 30%, the skipped days earn +3.4 bp OOS.
- SPY: IS Sharpe 0.81 to 1.50, OOS 0.20 to 0.83 (skip top 30%). IWM stays negative.
- The first sections of the .txt drop skipped days from the series, which inflates Sharpe a little. The flat-at-0 table above is the fair one.

## Verdict
This is the best filter found for noise-band momentum: skip the day after a prior-day move in the top 20-30% (band units). It held up in IS, in OOS, in 5 of 6 years, and on SPY.
**Hindsight warning:** this idea came after the OOS period had already been seen (topdays study). The OOS numbers are not clean. The clean test is the live paper sample from 2026-12-24 onward. Paper-trade it alongside the no-filter rule (noise_band_paper.py) before using it with money.
