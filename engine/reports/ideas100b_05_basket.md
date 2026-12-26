# New idea 5: component put basket vs the index put (2026-12-26)

**Verdict: NEAR-MISS.** The top-5 component put basket earns more than the QQQ put in full sample and OOS, but loses
in-sample and was much worse in 2022; the low-implied-correlation gate improves it but still trails in-sample.
- Plain basket (weight-sized, 5 names): 8.97% CAGR / 1.32 Sharpe / -9.21% DD vs QQQ 0.20-delta put 8.21% / 1.23 / -9.25%
  (same 338 Fridays). IS 1.64 vs 1.87 (worse), OOS 0.96 vs 0.55 (better), -top5 1.19 vs 1.10, worst week -6.34 vs -7.31.
  Credit 51.6 bp vs 36.0 bp of capital; worst single-name week -13.5%.
- 2022: basket +0.58% vs QQQ put +9.32% (single names fell harder than the index); 2025-03..05 -2.49% vs -1.03%;
  2020-02..04 +0.30% vs +0.89%. The tail years favour the index put; the gain comes from 2021 and 2024.
- Earnings filter (reporting names swapped to the QQQ put): 8.16% / 1.27, IS 1.49, OOS 0.99: not better.
- Implied-correlation proxy (QQQ ATM IV / weighted name ATM IV) terciles: basket minus QQQ median +10.7 / +9.3 / +6.3 bp
  (low / mid / high), positive in both halves in every tercile, best when correlation is low. Gate (basket only when the
  proxy is below its IS median 0.75): 9.43% / 1.47 / -9.55%, OOS 1.08, -top5 1.34, but IS 1.79 vs 1.87. High-correlation
  gate 6.96% / 1.04 (worse), so the ordering is right.
- Why not LEAD: fails in-sample even with the gate, 2022 is the opposite of what a hedge-of-the-stack leg needs, weights
  are approximate (no point-in-time holdings cached) and five names concentrate earnings / idiosyncratic gaps. Worth a
  re-test with point-in-time weights and the top-10 names if single-name chains are used for the wheel anyway.

Method: `engine/experiments/ideas100b/n05_basket.py`; Fridays, chain_1550 15:50 puts for QQQ and the names, expiry nearest
7 DTE (same expiry for all), 0.20-delta strikes by Black-Scholes delta, bid fills, cash-secured (capital = strike),
settled on the 16:00 expiry close in entry-day shares (split factor); EODHD report dates for the earnings filter.

```
Fridays: 349 (2020-01-03 .. 2026-12-11); names ['AAPL', 'AMZN', 'AVGO', 'GOOGL', 'META', 'MSFT', 'NVDA', 'TSLA']
weeks with all five names on the same expiry: 338; weeks with a name reporting: 19%
QQQ 0.20d put (base)                           CAGR   8.21 Shrp  1.23 DD   -9.25 | IS  1.87 OOS  0.55 | -top5wk  1.10 | worst wk  -7.31 | yrs 2020:2.0 2021:1.3 2022:1.5 2023:4.0 2024:0.5 2025:1.0 2026:0.2
component basket, 5 names                      CAGR   8.97 Shrp  1.32 DD   -9.21 | IS  1.64 OOS  0.96 | -top5wk  1.19 | worst wk  -6.34 | yrs 2020:2.3 2021:2.2 2022:0.1 2023:3.4 2024:1.8 2025:0.8 2026:0.4
component basket, earnings names -> QQQ put    CAGR   8.16 Shrp  1.27 DD   -9.55 | IS  1.49 OOS  0.99 | -top5wk  1.12 | worst wk  -6.34 | yrs 2020:1.9 2021:2.0 2022:0.2 2023:3.3 2024:1.4 2025:0.7 2026:1.1
  credit / capital median: QQQ 36.0 bp, basket 51.6 bp | worst single-name week -13.5%
  2020-02..04  QQQ put sum   0.89% worst  -7.31 | basket   0.30% worst  -6.25 | basket ex-earnings   0.12% worst  -6.25
  2022         QQQ put sum   9.32% worst  -4.26 | basket   0.58% worst  -4.58 | basket ex-earnings   1.30% worst  -4.58
  2025-03..05  QQQ put sum  -1.03% worst  -6.41 | basket  -2.49% worst  -6.34 | basket ex-earnings  -2.99% worst  -6.34
  2024-07..08  QQQ put sum  -3.07% worst  -3.39 | basket  -0.26% worst  -2.30 | basket ex-earnings  -0.98% worst  -2.30
== implied-correlation proxy (QQQ ATM IV / weighted name ATM IV): median 0.69
  low  n 113 | QQQ put med   27.8 bp p10   -38.0 worst  -354.5 | basket ex-earn med   37.5 bp p10   -40.9 worst  -291.3 | basket-QQQ med   10.7 | IS diff med    5.0 OOS   12.4
  mid  n 112 | QQQ put med   32.8 bp p10    21.4 worst  -672.1 | basket ex-earn med   40.0 bp p10   -75.3 worst  -634.1 | basket-QQQ med    9.3 | IS diff med    7.4 OOS   14.7
  high n 113 | QQQ put med   46.3 bp p10   -38.6 worst  -730.9 | basket ex-earn med   49.2 bp p10   -77.7 worst  -624.9 | basket-QQQ med    6.3 | IS diff med    5.6 OOS   11.1
gate: basket ex-earn when corr proxy < IS median 0.75 CAGR   9.43 Shrp  1.47 DD   -9.55 | IS  1.79 OOS  1.08 | -top5wk  1.34 | worst wk  -7.31 | yrs 2020:2.0 2021:1.8 2022:1.2 2023:3.0 2024:1.3 2025:0.6 2026:1.6
gate: basket ex-earn when corr proxy > IS median 0.75 CAGR   6.96 Shrp  1.04 DD  -10.44 | IS  1.56 OOS  0.47 | -top5wk  0.89 | worst wk  -6.72 | yrs 2020:1.9 2021:1.6 2022:0.4 2023:4.2 2024:0.5 2025:1.1 2026:-0.1
```
