# Wheel, put spread and 4% swing on the highest-beta stock of each sector (2026-12-26)

User: "what about the most beta stock of each sector", then "also test the 4% swing on top-beta stocks". Follow-up to
`cheap_sector_wheel.md` (sector ETF wheels 3-13% CAGR vs QQQ 29%).

## Wheel + monthly put spread (`engine/experiments/swing_wheel/top_beta_wheel.py`)
Pool = each sector ETF's first N-PORT roster (2019, frozen: later winners like PLTR/APP/SMCI can't enter) with EOD chains every
year 2020-2025 (~50 names; Energy only CVX, Real Estate only ARE, no Utilities). Month-end: highest trailing 126-session beta vs
QQQ in each sector, held next month. Same wheel and put spread as the stack. 2020-10..2026, CAGR / Sharpe / max DD.
Stitching shortcut (switching costs ignored) flatters every rotation here.

| book | full | 2020-23 | 2024+ |
|---|---|---|---|
| top-beta stock of each sector, equal weight, wheel | 11.26 / 1.08 / -12.1 | 7.03 / 0.72 | 16.08 / 1.46 |
| top-beta stock of the cheapest sector, wheel | 5.43 / 0.45 / -19.9 | 5.95 / 0.55 | 4.85 / 0.38 |
| all pool stocks equal weight, wheel | 8.91 / 1.11 / -10.3 | 6.48 / 0.84 | 11.62 / 1.40 |
| QQQ wheel (same window) | 23.35 / 1.40 / -13.5 | 21.84 / 1.40 | 25.03 / 1.41 |
| top-beta each sector, wheel + put spread | 9.43 / 1.10 / -7.3 | 5.03 / 0.71 | 14.44 / 1.45 |
| top-beta of cheapest sector, wheel + put spread | 0.84 / 0.13 / -22.7 | 2.61 / 0.29 | -1.06 / 0.03 |
| all pool stocks, wheel + put spread | 7.11 / 1.28 / -5.9 | 4.17 / 0.94 | 10.41 / 1.58 |
| QQQ wheel + put spread | 23.29 / 1.81 / -7.9 | 22.82 / 1.86 | 23.80 / 1.78 |

- Top-beta per sector beats the plain equal-weight pool by +2.4%/yr but at a lower Sharpe; it is all 2024+ (2020-23 +0.6%).
- Single sectors swing wildly: Technology top-beta (NVDA 36 months, MU, AMD) 10.5% with -42% DD; Communication (META) 24.5%
  but 46.7% in 2020-23 and 4.1% in 2024+; Real Estate (ARE) -4.5%.
- Single-stock wheels: best NVDA 23.0 / 0.79 / -41%, V 13.3 / 1.08; UNH -2.6%, WFC 0.9%.

## 4% swing (`backend/swing_top_beta.py`)
261 playbook '+ 4% day' trades (k0) 2017-03..2026-08; beta vs SPY 252 sessions at the prior month-end, ranked in the sector roster.

| group | n | mean | median | hit | +20% wins | <=-15% | mean w/o top 5 | 2017-23 | 2024+ |
|---|---|---|---|---|---|---|---|---|---|
| all | 261 | 7.4 | 7.4 | 75 | 25 | 1.9 | 7.1 | 8.2 | 4.1 |
| top 10% beta in sector | 35 | 5.3 | 4.2 | 74 | 20 | 5.7 | 2.8 | 3.9 | 9.9 |
| rest | 226 | 7.8 | 7.9 | 75 | 26 | 1.3 | 7.4 | 8.9 | 3.0 |
| raw beta top third | 89 | 6.8 | 5.9 | 76 | 27 | 3.4 | 5.9 | 6.9 | 6.4 |
| raw beta bottom third | 87 | 7.8 | 6.8 | 75 | 28 | 0.0 | 6.7 | 9.0 | 1.9 |

Top-beta stock of its sector: 4 trades only.

## Verdict
❌ Refuted. High-beta single stocks don't get anywhere near the QQQ wheel (23% / 1.40-1.81); the cheapest-sector version is worst.
The 4% swing on high-beta names is worse overall with a 3-4x bad tail; the 2024+ flip is 35 trades.
Residual bias: chains exist only for names someone fetched.
