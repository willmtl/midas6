# Wheel, monthly put spread and 4% swing on the cheapest sector (2026-12-26)

User: "could we then focus the 4% or wheel in that particular cheap sector". Cheap = lowest sector-specific valuation score
(`backend/sector_value_rotation.py`, see `sector_value_rotation.md`), picked at month-end for the next month.

## Wheel + monthly put spread (`engine/experiments/swing_wheel/cheap_sector_wheel.py`)
Only 6 sectors have option chains (XLE XLF XLI XLK XLP XLV). Same wheel as the stack (7d 0.20-delta puts, 0.50-delta calls on
down+intra days) and the stack's 2/8% OTM monthly put spread (re-buy after +3% rally, 4x take profit). 2020-03..2026, CAGR / Sharpe / max DD.

| book | full | 2020-23 | 2024+ |
|---|---|---|---|
| cheapest sector wheel | 8.35 / 0.58 / -23.9 | 13.01 / 0.75 | 2.62 / 0.27 |
| equal-weight 6 wheel | 8.85 / 0.87 / -17.8 | | |
| QQQ wheel | 29.09 / 1.53 / -13.5 | | |
| cheapest sector wheel + put spread | 8.33 / 0.53 / -18.1 | 13.90 / 0.80 / -17.1 | 1.55 / 0.18 / -16.1 |
| equal-weight 6 wheel + put spread | 9.73 / 1.08 / -11.6 | 9.25 / 0.96 | 10.36 / 1.25 / -8.4 |
| QQQ wheel + put spread | 28.90 / 1.93 / -8.35 | | |

- Pick was XLE 41 months, XLV 40, XLF 1, XLI 1: "cheap" mostly means energy or health care, the two weakest wheels.
- Cheapest vs QQQ: daily corr 0.22 (wheel) / 0.10 (with spread); beat QQQ in 28% / 32% of months.
- Stitched daily returns ignore switching costs, which flatters the rotation. Still about 20 points/yr below QQQ.
- Per sector, wheel + put spread: XLE 10.68, XLF 9.76, XLI 10.30, XLK 11.77, XLP 5.41, XLV 3.40, QQQ 28.90 CAGR.

## 4% swing (`backend/swing_cheap_sector.py`)
Playbook swing trades with a "+ 4% day" rule (entry k0, +20% target, 21 sessions), 2017-03..2026-08, 261 trades with exactly
one GICS sector. Split by the sector's rank at the month-end before entry. r in %.

| group | n | mean | median | hit | +20% wins | <= -15% | mean w/o top 5 | 2017-23 | 2024+ |
|---|---|---|---|---|---|---|---|---|---|
| all | 261 | 7.43 | 7.40 | 75% | 25% | 1.9% | 7.08 | 8.22 | 4.11 |
| cheapest 1 | 14 | 4.52 | 1.33 | 64% | 14% | 0% | -1.18 | 8.86 | -1.27 |
| cheapest 2 | 47 | 7.84 | 7.78 | 74% | 28% | 0% | 6.31 | 8.94 | 3.19 |
| cheapest 3 | 83 | 8.56 | 7.78 | 76% | 35% | 0% | 7.50 | 9.66 | 2.58 |
| not cheapest 3 | 178 | 6.90 | 7.27 | 75% | 20% | 2.8% | 6.49 | 7.50 | 4.64 |
| dearest 3 | 80 | 6.21 | 5.88 | 75% | 20% | 2.5% | 5.23 | 6.33 | 5.83 |

- Cheapest 3 sectors give more +20% wins (35% vs 20%) and no bad trades, but median is the same and in 2024+ it is
  worse than the rest (2.58 vs 4.64). Cheapest 1 is worse everywhere. Restricting would cut trades by two thirds.

## Verdict
❌ Wheel / put spread: refuted, the cheap sector is about 20 points/yr below the same rules on QQQ; the wheel's return is QQQ's drift.
❌ 4% swing: no reliable edge; the cheapest-3 tilt toward big wins reverses in 2024+. Keep the swing on its full universe.
