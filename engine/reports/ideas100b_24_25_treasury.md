# Ideas 24 and 25: Daily Treasury Statement signals (2026-12-26)

Main strategy for comparison: 67.3 / 2.97 / -12.5; IS 77.4 / 3.10; OOS 55.3 / 2.80; ex best 10 days 55.0 / 2.71.

**24 Withheld-tax nowcast: REFUTED.**
- Signal: year-on-year growth of the 20-day sum of withheld income and employment taxes. Median 4.7%; 2020 -5.7%, 2021 +21.4%.
- Screen: weak growth (bottom tercile) is not a bad stack week. Next-5-day medians:
  - IS: +45.6 bp (bottom tercile) / +58.6 / +37.9 (top).
  - OOS: +50.4 / +53.7 / +27.6.
- For QQQ, the bottom tercile comes before the best 20 days (IS +4.5%, OOS +1.9%), because the weak-growth weeks are mostly the 2020 crash.
- Gates (refit at 20 bp):
  - Bottom tercile -> stack 50%: 36.2 / 2.83.
  - Same gate at 2 bp: 54.6 / 2.95, OOS 47.3 / 2.74.
  - Growth < 0 -> stack 50%: 34.0 / 2.81.
  - Halving the shares overlay in the bottom tercile: 68.1 / 2.96, OOS 55.0 / 2.77, essentially the same as main.
- Caveat on the splice: DTS Table IV ends 2023-02-13 and Table II "Withheld Individual/FICA" starts 2023-02-14. With no overlap there is no scale factor (1.0 used), but the 2023-24 growth rates show no visible break.

**25 Liquidity-drain days (quarterly corporate tax dates): NEAR-MISS (needs an unrealistic 2 bp resize cost; n = 36).**
- Event study, tax day 0: QQQ is strong (median +0.52% IS, +0.65% OOS vs +0.13% on all days) and SOFR is firmer (+1 / +4 bp). The stack is also strong on day 0 (+0.24% / +0.22%).
- The weak day is day +1: stack median -0.07% IS and -0.05% OOS, vs +0.09% / +0.05% on all days.
- TGA jumps above $50B (ex post, 130 days) show nothing for the stack.
- Gates:
  - Stack -> bills on day 0: hurts.
  - Day 0 and day +1: 58.5 / 2.96 at 20 bp.
  - Day +1 only, refit at 20 bp: 62.4 / 2.98 / -13.3, OOS 52.9 / 2.82, ex best 10 days 51.4 / 2.72.
  - Day +1 only, refit at 2 bp: 67.6 / 3.00 / -13.1, OOS 56.5 / 2.89, ex best 10 days 55.3 / 2.75. This edges past main on every line, but the drawdown is worse and the gain is within noise.
  - Day +1 only, main weights: 65.6 / 2.91.
- Pausing an options stack for one day costs far more than 2 bp. A realistic version would only skip new entries on day +1. Low priority.

**Method:** `engine/experiments/ideas100b/n24_25_treasury.py` (harness `mixh.py`).
- Data, all in the shared cache: DTS Table IV federal tax deposits (engine/.cache/treasury/raw/federal_tax_deposits_p*.json), Table II (dts_deposits_withdrawals.parquet), and the operating cash balance (operating_cash_balance_p1.json, TGA).
- Timing: DTS values are used from t+2, because the DTS is published at 16:00 on t+1. Tax dates are scheduled in advance.
- Gate: the stack S.G is scaled down, with the rest in bills. Cost is 20 bp per unit change, with a 2 bp check.
- Refit: max CAGR subject to IS Sharpe >= 3.1, IS 2020-23, OOS 2024+.

```
shell shorts book: peak gross 1.66 since 2020 (sleeve scaled to 1 at that peak)
row                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year [2020, 2021, 2022, 2023, 2024, 2025, 2026]
stack alone                         42.1% 2.56 -11.0% | IS  42.9% 2.70  -7.0% | OOS  41.1% 2.40  -9.3% | ex-2020  38.2% 2.45 | ex best 10 days  34.3% 2.29 | +73% +15% +60% +34% +4% +62% +67%
MAIN (max CAGR, IS Sharpe >= 3.1)   67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%
Table II columns: ['record_date', 'account_type', 'transaction_type', 'transaction_catg', 'transaction_catg_desc', 'transaction_today_amt', 'transaction_mtd_amt', 'transaction_fytd_amt', 'table_nbr', 'table_nm', 'src_line_nbr', 'record_fiscal_year', 'record_fiscal_quarter', 'record_calendar_year', 'record_calendar_quarter', 'record_calendar_month', 'record_calendar_day']
Table IV 2018-01-02..2023-02-13 (1286d), Table II 2023-02-14..2026-12-23 (968d), overlap 0d, scale 1.000, overlap corr of 20d sums nan
withheld YoY (20d): 2019-02-11..2026-12-23, median 4.7%, p10 -6.2%, p90 16.5%
  by year median YoY: 2019 6.1%, 2020 -5.7%, 2021 21.4%, 2022 7.6%, 2023 0.3%, 2024 4.7%, 2025 4.8%, 2026 4.5%
  withheld YoY vs stack: next-5d stream P&L by tercile (IS cut-offs -0.005318 / 0.08503), bp
    IS  T1.0 n  321 med   45.6 mean   76.5 p5  -168.1 hit 67% | T2.0 n  321 med   58.6 mean   81.5 p5  -121.1 hit 71% | T3.0 n  321 med   37.9 mean   54.1 p5  -168.6 hit 64%
    OOS T1.0 n  133 med   50.4 mean   65.2 p5  -195.6 hit 69% | T2.0 n  494 med   53.7 mean   86.3 p5  -218.9 hit 65% | T3.0 n  118 med   27.6 mean   33.5 p5  -295.9 hit 58%
  withheld YoY vs QQQ: next-20d stream P&L by tercile (IS cut-offs -0.005318 / 0.08503), bp
    IS  T1.0 n  321 med  453.0 mean  379.8 p5  -551.7 hit 80% | T2.0 n  321 med  167.5 mean  151.8 p5  -974.3 hit 60% | T3.0 n  321 med  132.0 mean   34.2 p5 -1184.3 hit 55%
    OOS T1.0 n  131 med  187.2 mean  132.9 p5  -658.0 hit 71% | T2.0 n  486 med  178.3 mean  179.3 p5  -826.0 hit 67% | T3.0 n  113 med   57.0 mean   20.1 p5  -998.3 hit 55%
  YoY < 0 on 28% of days

== 24 withheld YoY bottom IS tercile -> stack 50%: stack on 87% avg exposure, 27% of days cut, 357 changes
  gated stack alone [20 bp/chg]     27.3% 2.01 -11.5% | IS  26.2% 2.13  -7.0% | OOS  28.8% 1.91 -11.5% | ex-2020  26.1% 1.94 | ex best 10 days  20.9% 1.69 | +36% +11% +43% +19% -2% +48% +48%
  main weights, gated stack [20 bp/chg]  55.1% 2.64 -13.3% | IS  63.8% 2.78  -9.5% | OOS  44.6% 2.44 -13.3% | ex-2020  47.9% 2.49 | ex best 10 days  44.1% 2.36 | +117% +23% +58% +79% +30% +59% +47%
  refit mix, gated stack [20 bp/chg]  36.2% 2.83  -8.9% | IS  41.4% 3.10  -6.0% | OOS  29.8% 2.46  -8.9% | ex-2020  32.8% 2.70 | ex best 10 days  29.8% 2.56 | +63% +16% +47% +47% +17% +41% +32%
    overlays: shares 42%, buyback 14%, noise long 30%, bull call 2%, btc sleeve gated 8%, btc sleeve 14%, btc capitulation 20%
  refit mix, gated stack [2 bp/chg]  54.6% 2.95 -11.9% | IS  60.6% 3.10  -8.7% | OOS  47.3% 2.74 -11.9% | ex-2020  49.0% 2.83 | ex best 10 days  45.3% 2.69 | +101% +21% +64% +73% +25% +66% +54%

== 24 withheld YoY bottom IS tercile -> stack 0%: stack on 73% avg exposure, 27% of days cut, 357 changes
  gated stack alone [20 bp/chg]     13.8% 1.16 -14.2% | IS  11.2% 1.07 -10.8% | OOS  17.4% 1.26 -14.2% | ex-2020  15.0% 1.22 | ex best 10 days   8.1% 0.76 | +6% +7% +27% +5% -9% +36% +31%
  main weights, gated stack [20 bp/chg]  43.6% 2.22 -14.1% | IS  51.0% 2.38  -9.6% | OOS  34.6% 2.00 -14.1% | ex-2020  38.9% 2.12 | ex best 10 days  33.6% 1.91 | +82% +20% +47% +68% +24% +48% +33%
  refit mix, gated stack [20 bp/chg] (IS Sharpe 3.1 infeasible: max Sharpe)  16.1% 2.52  -4.6% | IS  18.9% 2.85  -3.8% | OOS  12.6% 2.08  -4.6% | ex-2020  15.0% 2.48 | ex best 10 days  12.6% 2.25 | +25% +10% +22% +21% +8% +18% +12%
    overlays: shares 26%, buyback 6%, noise long 36%, bull call 2%, rsi2 34%, btc sleeve 10%, btc capitulation 8%
  refit mix, gated stack [2 bp/chg]  32.0% 2.85  -8.0% | IS  35.4% 3.10  -5.3% | OOS  27.9% 2.53  -8.0% | ex-2020  30.7% 2.83 | ex best 10 days  26.4% 2.60 | +42% +15% +44% +44% +16% +39% +30%

== 24 withheld YoY < 0 -> stack 50%: stack on 86% avg exposure, 28% of days cut, 369 changes
  gated stack alone [20 bp/chg]     26.2% 1.95 -11.7% | IS  25.0% 2.06  -7.0% | OOS  27.9% 1.86 -11.7% | ex-2020  25.2% 1.88 | ex best 10 days  19.8% 1.63 | +34% +11% +43% +16% -3% +47% +48%
  main weights, gated stack [20 bp/chg]  54.3% 2.61 -13.3% | IS  63.0% 2.76 -10.2% | OOS  43.8% 2.41 -13.3% | ex-2020  47.2% 2.46 | ex best 10 days  43.3% 2.33 | +116% +22% +58% +77% +29% +57% +47%
  refit mix, gated stack [20 bp/chg]  34.0% 2.81  -8.2% | IS  39.1% 3.10  -6.2% | OOS  27.6% 2.43  -8.2% | ex-2020  30.8% 2.70 | ex best 10 days  27.8% 2.55 | +59% +15% +45% +44% +16% +38% +30%
    overlays: shares 44%, buyback 12%, noise long 34%, bull call 2%, btc sleeve gated 6%, btc sleeve 14%, btc capitulation 20%
  refit mix, gated stack [2 bp/chg]  51.3% 2.94 -11.2% | IS  56.8% 3.10  -9.0% | OOS  44.4% 2.72 -11.2% | ex-2020  46.2% 2.83 | ex best 10 days  42.4% 2.68 | +93% +21% +61% +67% +23% +62% +52%
24 shares overlay x0.5 in bottom tercile, main weights  67.6% 2.97 -12.5% | IS  78.1% 3.11  -9.7% | OOS  55.0% 2.79 -12.5% | ex-2020  57.5% 2.80 | ex best 10 days  55.0% 2.71 | +160% +26% +72% +90% +36% +70% +61%
24 same, refit                      68.1% 2.96 -12.6% | IS  79.1% 3.10  -9.8% | OOS  55.0% 2.77 -12.6% | ex-2020  57.7% 2.79 | ex best 10 days  55.4% 2.70 | +165% +26% +72% +90% +37% +69% +61%
    overlays: shares 72%, buyback 22%, bull call 4%, btc sleeve gated 18%, btc sleeve 22%, btc capitulation 42%

=== 25: liquidity-drain days ===
TGA 2018-01-02..2026-12-23, 2254d, level 873B; daily change p99 117B
tax dates 36, TGA jump > 50B days 130 (31 coincide with tax dates)
  corporate tax dates        day +0 IS  n  21 | QQQ % med +0.52 mean -0.31 (all days med +0.13) | SOFR chg bp med +1.00 mean -0.90 (all days med +0.00) | stack % med +0.24 mean +0.20 (all days med +0.09)
  corporate tax dates        day +0 OOS n  15 | QQQ % med +0.65 mean +0.40 (all days med +0.13) | SOFR chg bp med +4.00 mean +4.13 (all days med +0.00) | stack % med +0.22 mean +0.33 (all days med +0.05)
  corporate tax dates        day +1 IS  n  21 | QQQ % med +0.12 mean +0.70 (all days med +0.13) | SOFR chg bp med +0.00 mean +2.76 (all days med +0.00) | stack % med -0.07 mean +0.02 (all days med +0.09)
  corporate tax dates        day +1 OOS n  15 | QQQ % med +0.03 mean -0.27 (all days med +0.13) | SOFR chg bp med -2.00 mean -3.27 (all days med +0.00) | stack % med -0.05 mean -0.30 (all days med +0.05)
  TGA jump > 50B (ex post)   day +0 IS  n  84 | QQQ % med +0.17 mean +0.17 (all days med +0.13) | SOFR chg bp med +0.00 mean +0.05 (all days med +0.00) | stack % med +0.13 mean +0.20 (all days med +0.09)
  TGA jump > 50B (ex post)   day +0 OOS n  46 | QQQ % med +0.24 mean +0.22 (all days med +0.13) | SOFR chg bp med +3.50 mean +3.87 (all days med +0.00) | stack % med +0.25 mean +0.22 (all days med +0.05)
  TGA jump > 50B (ex post)   day +1 IS  n  84 | QQQ % med +0.16 mean +0.33 (all days med +0.13) | SOFR chg bp med +0.00 mean +1.23 (all days med +0.00) | stack % med +0.10 mean +0.12 (all days med +0.09)
  TGA jump > 50B (ex post)   day +1 OOS n  46 | QQQ % med +0.02 mean -0.16 (all days med +0.13) | SOFR chg bp med -1.00 mean -1.28 (all days med +0.00) | stack % med +0.14 mean +0.12 (all days med +0.05)

== 25 stack -> bills on tax days (0,): stack on 98% avg exposure, 2% of days cut, 71 changes
  gated stack alone [20 bp/chg]     37.4% 2.35 -11.0% | IS  38.4% 2.49  -8.3% | OOS  36.1% 2.18  -9.8% | ex-2020  32.9% 2.19 | ex best 10 days  29.7% 2.06 | +74% +12% +50% +30% +4% +55% +57%
  main weights, gated stack [20 bp/chg]  62.8% 2.83 -10.6% | IS  72.9% 2.97  -8.9% | OOS  50.5% 2.64 -10.6% | ex-2020  52.4% 2.63 | ex best 10 days  50.7% 2.56 | +159% +23% +61% +86% +36% +65% +53%
  refit mix, gated stack [20 bp/chg]  57.0% 2.91  -9.3% | IS  65.6% 3.10  -7.9% | OOS  46.7% 2.65  -9.3% | ex-2020  47.9% 2.72 | ex best 10 days  46.8% 2.65 | +140% +21% +60% +72% +28% +63% +52%
    overlays: shares 62%, buyback 18%, noise long 2%, bull call 4%, btc sleeve gated 12%, btc sleeve 18%, btc capitulation 32%
  refit mix, gated stack [2 bp/chg]  63.1% 2.96  -9.5% | IS  72.7% 3.10  -8.1% | OOS  51.7% 2.76  -9.5% | ex-2020  53.1% 2.77 | ex best 10 days  51.7% 2.70 | +156% +24% +62% +84% +34% +67% +56%

== 25 stack -> bills on tax days (0, 1): stack on 96% avg exposure, 4% of days cut, 71 changes
  gated stack alone [20 bp/chg]     38.2% 2.42 -11.0% | IS  38.3% 2.52  -7.0% | OOS  38.2% 2.31  -9.8% | ex-2020  34.6% 2.31 | ex best 10 days  30.6% 2.14 | +67% +15% +51% +31% +3% +57% +64%
  main weights, gated stack [20 bp/chg]  63.7% 2.87 -11.4% | IS  73.0% 2.97  -8.7% | OOS  52.4% 2.73 -11.4% | ex-2020  53.9% 2.70 | ex best 10 days  51.6% 2.60 | +153% +25% +62% +87% +34% +66% +60%
  refit mix, gated stack [20 bp/chg]  58.5% 2.96 -10.3% | IS  65.8% 3.10  -8.3% | OOS  49.6% 2.77 -10.3% | ex-2020  50.3% 2.82 | ex best 10 days  48.3% 2.71 | +131% +22% +63% +73% +25% +67% +60%
    overlays: shares 68%, buyback 20%, bull call 4%, btc sleeve gated 12%, btc sleeve 16%, btc capitulation 32%
  refit mix, gated stack [2 bp/chg]  63.8% 3.00 -10.4% | IS  71.9% 3.10  -8.3% | OOS  53.8% 2.88 -10.4% | ex-2020  54.9% 2.86 | ex best 10 days  52.5% 2.75 | +142% +24% +64% +86% +33% +69% +62%

== 25 stack -> bills on tax days (1,): stack on 98% avg exposure, 2% of days cut, 72 changes
  gated stack alone [20 bp/chg]     40.0% 2.48 -11.0% | IS  39.7% 2.56  -7.0% | OOS  40.4% 2.38 -10.0% | ex-2020  37.2% 2.42 | ex best 10 days  32.3% 2.20 | +62% +16% +58% +32% +1% +61% +72%
  main weights, gated stack [20 bp/chg]  65.6% 2.91 -13.9% | IS  74.7% 3.01 -10.9% | OOS  54.6% 2.78 -13.9% | ex-2020  56.5% 2.78 | ex best 10 days  53.4% 2.65 | +147% +25% +68% +88% +32% +68% +66%
  refit mix, gated stack [20 bp/chg]  62.4% 2.98 -13.3% | IS  70.2% 3.10 -10.5% | OOS  52.9% 2.82 -13.3% | ex-2020  54.2% 2.86 | ex best 10 days  51.4% 2.72 | +135% +24% +68% +80% +27% +69% +67%
    overlays: shares 68%, buyback 20%, bull call 4%, btc sleeve gated 16%, btc sleeve 16%, btc capitulation 38%
  refit mix, gated stack [2 bp/chg]  67.6% 3.00 -13.1% | IS  76.8% 3.10 -10.1% | OOS  56.5% 2.89 -13.1% | ex-2020  58.1% 2.87 | ex best 10 days  55.3% 2.75 | +154% +28% +69% +89% +34% +69% +69%
```
