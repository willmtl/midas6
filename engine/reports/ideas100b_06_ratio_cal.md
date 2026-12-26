# New idea 6: ratio put calendar as the crash hedge (2026-12-26)

**Verdict: REFUTED.** The ratio put calendar is cheap because it is not a crash hedge: the short 7-DTE put loses more than
the two 35-DTE longs gain in the fast drops it is meant to cover.
- Cost: -5.2% total per $1 notional 2020-2026 vs -21.1% for the 2%/8% put spread, but the payoff is gone:
  2020-02-14..04-03 (QQQ -21.9%) ratio calendar -0.62% vs put spread +6.62%; 2022 -3.11% vs +14.79%;
  2025-02-21..04-25 +0.26% vs +4.85%. Only the slow 2024-07/08 dip paid (+4.46% vs +3.74%).
- QQQ down >5% weeks (n 15): ratio calendar median -134.6 bp, sum -7.97% (worst -3.31%) vs put spread +176.9 bp, +28.21%.
- On top of the stack: put spread 43.35% / 2.34 / DD -10.08, worst week -6.85; ratio calendar 47.30% / 2.42 but DD
  -12.31 and worst week -8.95 (deeper than the stack alone, -10.44 / -7.35): it adds tail risk instead of removing it.
  OOS Sharpe 2.09 vs 2.07, IS 2.73 vs 2.55: the higher CAGR is the lower cost, not protection. Scaled to the same total
  cost (x4.06) it is far worse (42.07% / 1.46 / DD -28.40).

Method: `engine/experiments/ideas100b/n06_ratio_cal.py`; Friday grid, QQQ chain_1550 15:50 quotes, buy at the ask / sell
at the bid, expiries at intrinsic on the 16:00 close, weekly marks at the mid, hedge per $1 of QQQ notional; base strikes
in % of spot as in the live put-spread rule, variant strikes by Black-Scholes delta. Stack = daily stack stream
compounded to Fridays, hedge P&L added at 1x stack equity.

```
Fridays with QQQ 15:50 puts: 349 (2020-01-03 .. 2026-12-11)
quotes missing (intrinsic used): base 3, variant 1
== hedge P&L per $1 QQQ notional, % (sum)
  year    base put spread   ratio put calendar   QQQ
  2020      -5.55              2.69              45.1
  2021      -2.22             -1.80              28.6
  2022      14.79             -3.11             -33.7
  2023     -13.00              1.82              54.8
  2024      -7.83             -1.47              27.0
  2025      -6.83              3.44              20.4
  2026      -0.42             -6.74               8.9
  total    -21.05             -5.18
  2020-02-14..2020-04-03   QQQ  -21.9% | base   6.62% (best wk  6.19) | ratio cal  -0.62% (best wk  3.87, worst wk -4.81)
  2022 (full year)         QQQ  -33.1% | base  14.79% (best wk  2.36) | ratio cal  -3.11% (best wk  2.06, worst wk -2.37)
  2022-01..06              QQQ  -29.6% | base  15.99% (best wk  2.36) | ratio cal  -0.93% (best wk  2.06, worst wk -2.37)
  2025-02-21..2025-04-25   QQQ  -10.2% | base   4.85% (best wk  1.92) | ratio cal   0.26% (best wk  2.20, worst wk -4.78)
  2024-07-12..2024-08-09   QQQ   -9.0% | base   3.74% (best wk  1.68) | ratio cal   4.46% (best wk  3.64, worst wk -0.77)
  QQQ down >5% weeks     n  15 | base median   176.9 bp sum  28.21% | ratio cal median  -134.6 bp sum  -7.97% worst -3.31%
  QQQ down 2-5% weeks    n  60 | base median    79.6 bp sum  58.49% | ratio cal median    27.7 bp sum  14.19% worst -2.37%
  QQQ up weeks           n 194 | base median   -49.4 bp sum -119.34% | ratio cal median     1.0 bp sum -27.76% worst -4.81%
  QQQ up >3% weeks       n  61 | base median   -96.0 bp sum -64.25% | ratio cal median   -14.5 bp sum -30.57% worst -4.81%
== on top of the stack (weekly; hedge on 1x stack equity; variant also scaled to the base's total cost)
stack alone                                    CAGR  48.09 Shrp  2.48 DD  -10.44 | IS  2.65 OOS  2.29 | -top5wk  2.39 | worst wk  -7.35 | yrs 2020:3.3 2021:1.3 2022:3.8 2023:2.7 2024:0.5 2025:2.8 2026:3.6
stack + base put spread                        CAGR  43.35 Shrp  2.34 DD  -10.08 | IS  2.55 OOS  2.07 | -top5wk  2.19 | worst wk  -6.85 | yrs 2020:3.1 2021:0.9 2022:5.4 2023:1.1 2024:-0.0 2025:2.6 2026:3.7
stack + ratio put calendar                     CAGR  47.30 Shrp  2.42 DD  -12.31 | IS  2.73 OOS  2.09 | -top5wk  2.27 | worst wk  -8.95 | yrs 2020:3.9 2021:1.2 2022:3.1 2023:2.8 2024:0.3 2025:3.4 2026:3.0
stack + ratio put calendar x4.06               CAGR  42.07 Shrp  1.46 DD  -28.40 | IS  1.79 OOS  1.11 | -top5wk  1.18 | worst wk -14.78 | yrs 2020:3.3 2021:0.3 2022:1.3 2023:2.8 2024:0.0 2025:2.7 2026:1.1
== hedge streams alone (weekly P&L per $1 notional)
base put spread                                CAGR  -3.34 Shrp -0.44 DD  -32.83 | IS -0.20 OOS -0.82 | -top5wk -0.93 | worst wk  -3.24 | yrs 2020:-0.6 2021:-0.3 2022:1.8 2023:-2.5 2024:-1.2 2025:-1.2 2026:-0.1
ratio put calendar                             CAGR  -0.94 Shrp -0.13 DD  -11.40 | IS -0.02 OOS -0.28 | -top5wk -0.61 | worst wk  -4.81 | yrs 2020:0.3 2021:-0.5 2022:-0.5 2023:1.0 2024:-0.3 2025:0.6 2026:-1.3
```
