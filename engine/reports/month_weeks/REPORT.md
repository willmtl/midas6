# Week-of-month returns (TradingView daily, 2015+)

Week-of-month seasonality on TradingView daily bars from 2015: each month cut by trading-session rank into wk1
(sessions 1-5), wk2 (6-10), wk3 (11-15), mid (16 to the last 6) and last5 (the month's last 5 sessions), plus the
turn of the month (last session + first 3). Per bucket and month: the summed log return. Reports the mean (%),
share of months up, t-stat and the share of years whose mean was positive, for SPY and pooled over the universe
(each month the names' average). Bars: tv.bars(tk, "D") (fetch with tv/tv_fetch.js <tk> D 3000).
  deck-stack exec backend -- python -m engine.experiments.month_weeks

## SPY

|  | mean % | months up | t | years + | months |
| --- | --- | --- | --- | --- | --- |
| wk1 | 0.42 | 0.63 | 2.13 | 0.75 | 142 |
| wk2 | 0.28 | 0.61 | 1.53 | 0.67 | 142 |
| wk3 | -0.12 | 0.60 | -0.61 | 0.42 | 142 |
| mid | -0.00 | 0.51 | -0.02 | 0.42 | 94 |
| last5 | 0.34 | 0.56 | 1.89 | 0.83 | 142 |
| turn(last1+first3) | 0.25 | 0.58 | 1.55 | 0.67 | 142 |

## Universe pooled (37 names, each month the names' average)

|  | mean % | months up | t | years + | months |
| --- | --- | --- | --- | --- | --- |
| wk1 | 0.55 | 0.63 | 2.56 | 0.75 | 142 |
| wk2 | 0.41 | 0.61 | 2.14 | 0.75 | 142 |
| wk3 | 0.01 | 0.60 | 0.06 | 0.42 | 142 |
| mid | 0.03 | 0.52 | 0.22 | 0.50 | 94 |
| last5 | 0.37 | 0.58 | 1.98 | 0.83 | 142 |
| turn(last1+first3) | 0.32 | 0.59 | 1.91 | 0.67 | 142 |

## SPY by year (mean %)

| time | wk1 | wk2 | wk3 | mid | last5 | turn(last1+first3) |
| --- | --- | --- | --- | --- | --- | --- |
| 2015 | 0.42 | 0.17 | 0.02 | -0.12 | -0.32 | 0.16 |
| 2016 | -0.13 | -0.06 | 0.94 | -0.02 | 0.03 | -0.14 |
| 2017 | 0.44 | 0.32 | 0.10 | 0.17 | 0.53 | 0.38 |
| 2018 | 0.12 | -0.30 | -0.50 | -0.69 | 0.65 | -0.24 |
| 2019 | 0.53 | 0.62 | 0.86 | -0.46 | 0.41 | 0.31 |
| 2020 | 1.83 | -0.06 | -1.10 | 0.43 | 0.25 | 1.23 |
| 2021 | 1.71 | 0.35 | -0.18 | 0.61 | -0.34 | 0.22 |
| 2022 | -0.47 | -1.20 | -0.63 | 0.20 | 0.37 | -0.21 |
| 2023 | 0.60 | 0.92 | -0.44 | -0.37 | 0.92 | 0.54 |
| 2024 | 0.41 | 1.02 | 0.40 | -0.16 | 0.01 | -0.39 |
| 2025 | -0.84 | 1.09 | -0.20 | 0.90 | 0.62 | 0.14 |
| 2026 | 0.39 | 0.54 | -0.81 | -0.72 | 0.99 | 1.04 |
