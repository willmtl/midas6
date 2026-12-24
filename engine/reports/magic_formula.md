# Magic formula (video SNKRYjuQVtw)

**Claim:** Greenblatt's magic formula over 2017-2026: market cap at least $500M, profitable, ranked by earnings yield (EBIT/EV) plus return on capital, top 30 held a year. The video says it beat its 4,000-name base pool by more than 5 points a year, roughly matched the S&P 500, and fell only 6.9% in 2022 while SPY fell 20%.

**Test:** `backend/magic_formula_study.py`, output in `engine/reports/magic_formula.txt`.
- Data: point-in-time FinancialReport, with EBIT taken as trailing-12-month operating income.
- ROC = EBIT / (equity + debt - cash). We have no net PP&E field, so invested capital stands in for Greenblatt's NWC + net fixed assets.
- Universe: US names only, financials and utilities excluded, delisted names included. The median month has 604 eligible names.
- Portfolio: 12 overlapping monthly sleeves of 30 names, each held 12 months.
- Base pool: equal weight of every eligible name. Fundamentals only allow tests from 2016-11 to 2026-11.

| Window | Magic CAGR | Pool | SPY | Magic maxDD | Magic CAGR w/o best 5% months | Magic minus pool |
|---|---|---|---|---|---|---|
| 2017+ | +11.5% | +12.7% | +14.5% | -37% | +3.8% | -0.5%/yr, t -0.2 |
| 2017-21 | +10.1% | +16.1% | +18.3% | -37% | +0.8% | -4.5%/yr, t -1.4 |
| 2022+ | +12.8% | +9.4% | +10.6% | -24% | +6.9% | +3.6%/yr, t +1.0 |

Calendar years, magic / pool / SPY: 2021 11 / 23 / 29, 2022 -13 / -12 / -18, 2024 10.5 / 10 / 25, 2025 **36** / 19 / 18.

**Verdict: refuted.**
- There is no edge over the pool for 2017+ (t -0.2), and the formula lags SPY by 3 points a year with a deeper drawdown.
- The 2022+ lead is a single year: 2025, +36% vs +19%. In 2022, 2023, 2024 and 2026 the formula is level with the pool.
- 2022 shows no protection: -13%, close to the pool's -12%, not the video's -6.9%.
- Not adopted. This agrees with the earlier value studies (value_composite, value_ttm_bakeoff), where value sorts showed no edge on this universe.
