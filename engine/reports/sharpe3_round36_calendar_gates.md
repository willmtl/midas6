## Sharpe-3 round 36: calendar gates on p4: quarterly witching weeks, mega-cap earnings clusters (2026-12-24) — refuted / blocked

Code: `backend/sharpe3_calendar_gate.py`. Witching week = Mon-Fri week holding the 3rd Friday of Mar/Jun/Sep/Dec (8% of days). IS 2020-03-03..2022, OOS 2023+.

Witching weeks: p4 Sharpe inside IS 0.46 / OOS 0.73, outside 3.25 / 2.64, but by year inside: 2020 3.19, 2021 −2.94, 2022 −0.97, 2023 2.37, 2024 2.22, 2025 3.08, 2026 −5.83. Three of four OOS years are fine; the low OOS figure is 2026 alone.
| variant | IS | OOS | OOS without 10 best |
|---|---|---|---|
| p4 | 2.95 | 2.53 | 2.10 |
| flat in witching weeks | 3.11 | 2.53 | 2.10 |
| half in witching weeks | 3.08 | 2.54 | 2.11 |
| flat witching + round 33 turbulence half-gate | 3.17 | 2.80 | 2.37 |
| same + .5 EY | 3.29 | 2.91 | 2.49 |
| round 33 turbulence gate + .5 EY (reference) | 3.22 | 2.88 | 2.47 |
Verdict: refuted. No OOS gain on its own; +0.03 on top of the turbulence gate is noise, and the IS effect comes from 2021-22 only.

Mega-cap earnings clusters (backlog 22): blocked. core_earningsevent has no rows for AAPL MSFT NVDA AMZN GOOGL META TSLA. Unblocks with: a megacap earnings-date history (EODHD earnings calendar covers it).

### Update: mega-cap earnings clusters, unblocked with the EODHD earnings calendar
Data: `backend/_megacap_earn.csv` (EODHD calendar, 224 report dates 2019-01..2026-11, 32 per name). Cluster day = >= 2 of the 7 mega-caps reported in the trailing 5 trading days (13% of days).
p4 earns more inside clusters, not less: IS 5.54 / OOS 3.27 inside vs 2.64 / 2.42 outside; inside by year 2020 7.27, 2021 3.86, 2022 5.71, 2023 1.46, 2024 0.83, 2025 2.89, 2026 6.92 (positive every year, above outside in 5 of 7).
| variant | IS | OOS | OOS without 10 best |
|---|---|---|---|
| flat in clusters | 2.48 | 2.24 | 1.77 |
| half in clusters | 2.76 | 2.43 | 1.99 |
| 1.25x in clusters + turbulence half-gate + .5 EY | 3.26 | 2.84 | 2.41 |
| 1.5x (IS pick) + turbulence + .5 EY | 3.27 | 2.78 | 2.34 |
| 2x + turbulence + .5 EY | 3.26 | 2.64 | 2.15 |
| turbulence + .5 EY (round 33 reference) | 3.22 | 2.88 | 2.47 |
Verdict: refuted both ways. Gating cuts p4's best days; sizing up adds volatility faster than return, and every OOS figure is below the turbulence gate alone. Backlog 22 closed.
