# QQQ noise-band intraday momentum, exploration pass (2026-12-24): edge survives real costs, but lives in a few days; still a lead

Earlier passes: `noise_band.md`, `noise_band_perfect.md`. Scripts: `engine/experiments/noise_band_explore.py` (costs, 96-variant grid,
SPY/IWM, tails) and `noise_band_explore_cells.py` (named cells of the same grid). Raw output: `noise_band_explore.txt`, `noise_band_explore_cells.txt`.
Numbers: CAGR / Sharpe / maxDD; IS 2020-23, OOS 2024+ (to 2026-11). Next-minute-open fill, exit 15:59 close, lookback 14, both sides.
Paper rules = band 1 sigma, checks every 30 min, exit max(band, VWAP).

## 1. Cost realism
- QQQ quoted spread floor (1 cent / price, daily median): 0.39 bp (2020), 0.28-0.33 (2021-23), 0.22 (2024), 0.18 (2025), 0.14 (2026). Half of it is paid per side.
- Abdi-Ranaldo on 1m bars returns ~0 for QQQ and SPY (minute volatility swamps a 1-tick bounce). Not usable at this frequency.
- 1m high-low range 4-9 bp per bar: a loose upper bound, not a cost.
- Waiting one minute (signal close to next open) costs +0.05 bp per side. Fill timing doesn't matter.
- Realistic all-in cost per side for small size: ~0.1 bp half-spread + ~0.07 bp IBKR commission ($0.0035/share at ~$500) + SEC fee on sells ≈ 0.2-0.5 bp.
- **Break-even cost per side, paper rules: 2.74 bp overall.** By year: 2020 1.3, 2021 2.0, 2022 3.9, 2023 3.9, 2024 2.6, 2025 2.6, 2026 2.5. That is 5-10x the realistic cost. 2020-21 were thin (break-even 1.3-2.0 bp).
- Paper rules by cost per side (all | IS | OOS Sharpe): 0 bp 1.34 | 1.35 | 1.33; 0.5 bp 1.09 | 1.11 | 1.07; 1 bp 0.85 | 0.87 | 0.81; 2 bp 0.36; 3 bp -0.13.
- Trades on 60% of days, 3.1 sides per traded day, 461 sides a year.

## 2. Variants that trade less: 96 variants, picked on IS, 1 bp
Grid: band 1 / 1.25 / 1.5 / 2 sigma x checks every 30 / 60 min x exit paper / VWAP / hold to close x max one entry per day or unlimited x skip low-vol days (band sigma below its 250-day median) or not.
- 91% of variants have IS Sharpe > 0 and 100% OOS > 0.
- **The IS plateau pick overfit again**: band 1, 30 min, VWAP exit. IS 1.29, OOS 0.51 (paper rules 0.81). OOS break-even 2025 1.1 bp, 2026 1.9 bp.
- Medians, IS / OOS / sides a year:
  - band: 1.0 0.80 / 0.81 / 246; 1.25 0.95 / 0.86 / 195; 1.5 0.53 / 0.69 / 156; 2.0 0.19 / 0.86 / 95.
  - once per day: 0.54 / 0.67 vs unlimited 0.60 / 0.84. No re-entry hurts.
  - skip low vol: 0.47 / 0.85 / 101 vs 0.90 / 0.76 / 217.
  - exit: hold 0.56 / 0.90, VWAP 0.97 / 0.69, paper 0.45 / 0.69.

One change at a time from the paper rules (all cells inside the 96-variant grid):

| cell | sides/yr | IS 1 bp | OOS 1 bp | OOS 0.5 bp | OOS without top 5 days | break-even/side |
|---|---|---|---|---|---|---|
| paper rules | 461 | 0.87 | 0.81 | 1.07 | 0.03 | 2.74 bp |
| hourly checks | 336 | **1.33** | 0.95 | 1.14 | 0.21 | 4.09 bp |
| skip low-vol days | 221 | 0.58 | 0.99 | 1.13 | 0.18 | 3.68 bp |
| hourly + skip low vol | 161 | 0.80 | 1.10 | 1.21 | 0.40 | 5.25 bp |
| once per day | 300 | 0.57 | 0.78 | 0.98 | 0.07 | 2.66 bp |
| hold to close | 300 | 0.96 | 0.61 | 0.73 | -0.06 | 4.32 bp |
| band 1.5 | 291 | 0.61 | 0.63 | 0.86 | -0.22 | 2.47 bp |
| band 2 | 178 | -0.50 | 0.73 | 0.89 | -0.17 | 1.13 bp |

- Hourly checks is the only single change that IS supports: IS 0.87 → 1.33, OOS 0.81 → 0.95, 27% fewer sides, break-even 4.1 bp.
- Skipping low-vol days looks good OOS but is worse IS. It is chosen after seeing OOS, so it stays a hypothesis.

## 3. SPY and IWM (1 bp, all | IS | OOS)
- SPY paper rules: 2.1 / 0.32 / -15.2 | IS 0.66 | OOS -0.28; break-even 1.50 bp. With the IS pick: OOS -0.08.
- IWM paper rules: -11.8 / -1.25 / -61.3, negative in every period; break-even -1.34 bp (loses before costs).
- The effect is QQQ-specific. The cross-ticker check fails, as it did in the first pass.

## 4. Tails (paper rules, 1 bp)
- All: 1027 traded days, win 44%, median day -6.8 bp. The top 10% of days (102) sum to +160%, the rest to -105%.
- Without the top 5 days: all 0.57, IS 0.53, **OOS 0.03**. Without the top 10%: -2.5 Sharpe in every period.
- By year: 2020 +1.4% (0.12), 2021 +4.6% (0.66), 2022 +14.9% (1.23), 2023 +12.8% (2.04), 2024 +7.2% (1.08), 2025 +7.4% (0.67), 2026 +6.5% (0.85). Positive every year.
- Profile: many small losses plus a few trend days that pay for them. This is normal for momentum and convex, but the OOS edge is about 5 days.

## Verdict: keep as lead, not adopted
- Cost is not the problem: break-even 2.7 bp per side (4.1 bp with hourly checks) against ~0.2-0.5 bp real cost for QQQ.
- The problem is concentration and cross-ticker failure. OOS Sharpe without the 5 best days is ~0, and SPY / IWM don't work.
- Paper-trade candidate: the paper rules with **hourly checks** (IS-supported, 336 sides a year). Measure real fill vs the 1m open over 40+ trades.
- Adopt only if real cost per side is ≤1 bp AND the sleeve is sized small (it adds to the stack only through rare trend days).
