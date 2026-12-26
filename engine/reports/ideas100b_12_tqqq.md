# New idea 12: TQQQ cash-secured put at matched tail risk (2026-12-26)

**Verdict: REFUTED.** A TQQQ put sized to the same -10% QQQ tail pays about half the credit of the QQQ put, so it earns
less for the same capital: 0.10-delta TQQQ 5.93% CAGR / 1.13 Sharpe vs QQQ 0.20-delta 8.41% / 1.27 (same Fridays,
15:50 QQQ quotes); without the top 5 weeks 0.94 vs 1.14.
- Credit per unit of -10% tail: TQQQ 0.10 delta 0.026 vs QQQ 0.049 (median); TQQQ 0.20 delta 0.048, the same as QQQ, so
  TQQQ is not richer per unit of tail; it is just a smaller position (TQQQ notional 0.31-0.36 of the QQQ strike).
- The 0.10-delta TQQQ put has a smaller drawdown (-6.98 vs -9.25) and a slightly higher OOS Sharpe (0.63 vs 0.56), but
  IS is lower (1.78 vs 1.94) and it lost more in 2020-02..04 (-4.25% vs +0.89%). 2022 and 2025-04 are about equal.
- Same result against QQQ quoted at 16:15 like TQQQ (5.76 / 1.12 vs 7.94 / 1.18).
- Gate (swap to TQQQ only when TQQQ IV / 3 is rich vs QQQ IV, IS median): 7.52 / 1.24 vs 8.41 / 1.27. Not better.

Method: `engine/experiments/ideas100b/n12_tqqq.py`; Friday entries, expiry nearest 7 DTE, puts picked by Black-Scholes
delta, sold at the bid, cash-secured (capital = QQQ strike), settled on the 16:00 expiry close in entry-day shares.
TQQQ quotes are 16:15 EOD (chain_eod; no 15:50 TQQQ chain cached). Tail match assumes TQQQ moves 3x QQQ (-30% for -10%).

```
Fridays with QQQ 15:50 and TQQQ EOD chains: 349 (2020-01-03 .. 2026-12-11)
weeks with all four puts: 348
== vs QQQ put quoted at 15:50
QQQ 0.20d put (qa)                             CAGR   8.41 Shrp  1.27 DD   -9.25 | IS  1.94 OOS  0.56 | -top5wk  1.14 | worst wk  -7.31 | yrs 2020:2.0 2021:1.8 2022:1.4 2023:4.0 2024:0.5 2025:1.0 2026:0.2
TQQQ 10-delta put, tail-matched                CAGR   5.93 Shrp  1.13 DD   -6.98 | IS  1.78 OOS  0.63 | -top5wk  0.94 | worst wk  -6.17 | yrs 2020:0.8 2021:3.0 2022:2.4 2023:5.6 2024:0.2 2025:1.0 2026:0.5 | TQQQ notional / QQQ strike median 0.36
    credit per unit -10% tail: QQQ median 0.049, TQQQ 0.026 | credit / capital: QQQ median 35.6 bp, TQQQ 18.8 bp
    2022: QQQ put sum   9.14% worst  -4.26 | TQQQ sum   9.62% worst  -3.33
    2025-03..05: QQQ put sum  -1.03% worst  -6.41 | TQQQ sum   1.32% worst  -5.82
    2020-02..04: QQQ put sum   0.89% worst  -7.31 | TQQQ sum  -4.25% worst  -6.17
    QQQ down >3% weeks (n 49): QQQ put mean -1.13% worst  -7.31 | TQQQ mean -0.61% worst  -6.17
TQQQ 20-delta put, tail-matched                CAGR   5.49 Shrp  0.88 DD   -8.74 | IS  1.24 OOS  0.48 | -top5wk  0.74 | worst wk  -6.28 | yrs 2020:1.2 2021:1.3 2022:0.6 2023:3.2 2024:0.4 2025:0.8 2026:0.2 | TQQQ notional / QQQ strike median 0.31
    credit per unit -10% tail: QQQ median 0.049, TQQQ 0.048 | credit / capital: QQQ median 35.6 bp, TQQQ 34.7 bp
    2022: QQQ put sum   9.14% worst  -4.26 | TQQQ sum   3.87% worst  -3.99
    2025-03..05: QQQ put sum  -1.03% worst  -6.41 | TQQQ sum  -0.93% worst  -5.99
    2020-02..04: QQQ put sum   0.89% worst  -7.31 | TQQQ sum  -3.46% worst  -6.28
    QQQ down >3% weeks (n 49): QQQ put mean -1.13% worst  -7.31 | TQQQ mean -1.27% worst  -6.28
== vs QQQ put quoted at 16:15 EOD
QQQ 0.20d put (qe)                             CAGR   7.94 Shrp  1.18 DD   -9.45 | IS  1.69 OOS  0.59 | -top5wk  1.06 | worst wk  -7.75 | yrs 2020:1.3 2021:2.0 2022:1.6 2023:3.7 2024:0.5 2025:1.1 2026:0.3
TQQQ 10-delta put, tail-matched                CAGR   5.76 Shrp  1.12 DD   -6.69 | IS  1.70 OOS  0.61 | -top5wk  0.94 | worst wk  -6.58 | yrs 2020:0.8 2021:3.0 2022:2.4 2023:5.6 2024:0.2 2025:1.0 2026:0.5 | TQQQ notional / QQQ strike median 0.36
    credit per unit -10% tail: QQQ median 0.049, TQQQ 0.026 | credit / capital: QQQ median 36.4 bp, TQQQ 19.0 bp
    2022: QQQ put sum  10.49% worst  -4.31 | TQQQ sum   9.52% worst  -3.35
    2025-03..05: QQQ put sum  -0.54% worst  -6.21 | TQQQ sum   0.10% worst  -5.64
    2020-02..04: QQQ put sum  -4.07% worst  -7.75 | TQQQ sum  -4.36% worst  -6.58
    QQQ down >3% weeks (n 49): QQQ put mean -1.23% worst  -7.75 | TQQQ mean -0.60% worst  -6.58
TQQQ 20-delta put, tail-matched                CAGR   4.60 Shrp  0.75 DD  -10.85 | IS  0.97 OOS  0.48 | -top5wk  0.65 | worst wk  -6.69 | yrs 2020:0.4 2021:1.3 2022:0.6 2023:3.2 2024:0.4 2025:0.8 2026:0.2 | TQQQ notional / QQQ strike median 0.31
    credit per unit -10% tail: QQQ median 0.049, TQQQ 0.048 | credit / capital: QQQ median 36.4 bp, TQQQ 35.0 bp
    2022: QQQ put sum  10.49% worst  -4.31 | TQQQ sum   3.71% worst  -4.02
    2025-03..05: QQQ put sum  -0.54% worst  -6.21 | TQQQ sum  -1.09% worst  -5.80
    2020-02..04: QQQ put sum  -4.07% worst  -7.75 | TQQQ sum  -9.09% worst  -6.69
    QQQ down >3% weeks (n 49): QQQ put mean -1.23% worst  -7.75 | TQQQ mean -1.39% worst  -6.69
== gate: TQQQ 0.10d when (TQQQ IV / 3) / QQQ IV > IS median 0.927, else QQQ 0.20d (15:50)
gated swap                                     CAGR   7.52 Shrp  1.24 DD   -7.31 | IS  1.80 OOS  0.69 | -top5wk  1.03 | worst wk  -7.31 | yrs 2020:1.6 2021:2.3 2022:1.9 2023:3.2 2024:0.1 2025:1.2 2026:0.6
QQQ 0.20d put (15:50) again                    CAGR   8.41 Shrp  1.27 DD   -9.25 | IS  1.94 OOS  0.56 | -top5wk  1.14 | worst wk  -7.31 | yrs 2020:2.0 2021:1.8 2022:1.4 2023:4.0 2024:0.5 2025:1.0 2026:0.2
```
