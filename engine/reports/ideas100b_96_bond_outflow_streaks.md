# Idea 96: bond fund outflow streaks -> HYG / LQD

**Verdict: NEAR-MISS (too few events to confirm out of sample).** Idea 96: buy HYG / LQD after a streak of bond-fund outflows.

- Data: ICI monthly mutual-fund bond flows, 2007-2026. Months known 30 days after month end.
  - The cached ICI file has no months for 2021-22 and only 7 for 2017.
  - The weekly series is gappy Wayback snapshots, so the weekly runs are too sparse to use (n 3-4).
- ETF prices: EODHD daily from 2005 (newly fetched into engine/.cache/eod_daily). The cached ETF files start only in 2016-12.
- Start of a 2-month outflow run, next 20 sessions (11 events):
  - Dates: 2008-12, 2011-01, 2013-08, 2014-12, 2015-09, 2016-02, 2017-01, 2018-12, 2020-06, 2023-10, 2025-05. Several are well-known credit lows.
  - HYG median: before 2020 +2.40% (hit 100%, p10 +0.69%, n 8) vs all-days control +0.63%; 2020-23 +1.28% (n 2); 2024+ +1.84% (n 1).
  - HYG minus IEF: before 2020 +2.08% (hit 88%); 2020-23 -1.00% (n 2).
  - LQD: before 2020 +1.05% (hit 100%); 2020-23 +4.50% (n 2); 2024+ +2.08% (n 1).
- Every month inside a run of 2+ outflow months (25 events):
  - HYG: before 2020 +0.82% (hit 84%) vs control +0.63%; 2024+ +0.45% (n 3) vs +0.52%.
  - LQD minus IEF: before 2020 +0.70% vs +0.11%; 2024+ -0.21% (n 3).
- A run of 3 months is weaker: HYG before 2020 +0.49% (hit 67%, n 6).
- Inflow months as a comparison: HYG +0.60%, the same as the control.
- Read: the first month of a run behaves like a capitulation signal, but only 3 events fall in 2020+ (the ICI 2021-22 gap makes this worse). Too rare to move the mix, and not testable out of sample now.
  - To revisit: backfill ICI 2021-22 (ici.org monthly "Trends" release history) and rerun.
- Variants tried: 4 monthly (run start at k = 2 and k = 3, every month in a run, inflow comparison) and 2 weekly.

## Output

```
monthly mf bond_total: 202 months 2007-01-31 .. 2026-10-31

== monthly: 2th consecutive month of mutual-fund bond outflows: 11 events
    HYG     <2020  : n   8 med  +2.40% p10  +0.69% p90  +8.82% mean  +4.27% hit 100% | control med +0.63% hit 54%
    HYG     2020-23: n   2 med  +1.28% p10  -1.52% p90  +4.09% mean  +1.28% hit 50% | control med +0.37% hit 59%
    HYG     2024+  : n   1 med  +1.84% p10  +1.84% p90  +1.84% mean  +1.84% hit 100% | control med +0.52% hit 70%
    LQD     <2020  : n   8 med  +1.05% p10  +0.60% p90  +5.41% mean  +2.49% hit 100% | control med +0.46% hit 64%
    LQD     2020-23: n   2 med  +4.50% p10  +2.41% p90  +6.60% mean  +4.50% hit 100% | control med -0.07% hit 49%
    LQD     2024+  : n   1 med  +2.08% p10  +2.08% p90  +2.08% mean  +2.08% hit 100% | control med +0.37% hit 59%
    HYG-IEF <2020  : n   8 med  +2.08% p10  -0.17% p90  +7.21% mean  +3.16% hit 88% | control med +0.35% hit 48%
    HYG-IEF 2020-23: n   2 med  -1.00% p10  -2.19% p90  +0.19% mean  -1.00% hit 50% | control med +0.79% hit 67%
    HYG-IEF 2024+  : n   1 med  +0.24% p10  +0.24% p90  +0.24% mean  +0.24% hit 100% | control med +0.42% hit 60%
    LQD-IEF <2020  : n   8 med  +0.80% p10  -0.40% p90  +3.80% mean  +1.38% hit 75% | control med +0.11% hit 55%
    LQD-IEF 2020-23: n   2 med  +2.22% p10  +1.74% p90  +2.70% mean  +2.22% hit 100% | control med +0.16% hit 56%
    LQD-IEF 2024+  : n   1 med  +0.48% p10  +0.48% p90  +0.48% mean  +0.48% hit 100% | control med +0.11% hit 56%
    dates: 2008-12-01, 2011-01-31, 2013-08-30, 2014-12-01, 2015-09-30, 2016-02-01, 2017-01-30, 2018-12-31, 2020-06-01, 2023-10-30, 2025-05-30

== monthly: 3th consecutive month of mutual-fund bond outflows: 7 events
    HYG     <2020  : n   6 med  +0.49% p10  -1.66% p90  +2.09% mean  +0.31% hit 67% | control med +0.63% hit 54%
    HYG     2020-23: n   1 med  +3.19% p10  +3.19% p90  +3.19% mean  +3.19% hit 100% | control med +0.37% hit 59%
    HYG     2024+  : n 0 | control med +0.52% hit 70%
    LQD     <2020  : n   6 med  +0.40% p10  -1.23% p90  +2.89% mean  +0.69% hit 67% | control med +0.46% hit 64%
    LQD     2020-23: n   1 med  +4.87% p10  +4.87% p90  +4.87% mean  +4.87% hit 100% | control med -0.07% hit 49%
    LQD     2024+  : n 0 | control med +0.37% hit 59%
    HYG-IEF <2020  : n   6 med  +1.00% p10  -1.21% p90  +2.89% mean  +0.89% hit 67% | control med +0.35% hit 48%
    HYG-IEF 2020-23: n   1 med  -0.58% p10  -0.58% p90  -0.58% mean  -0.58% hit 0% | control med +0.79% hit 67%
    HYG-IEF 2024+  : n 0 | control med +0.42% hit 60%
    LQD-IEF <2020  : n   6 med  +0.77% p10  +0.04% p90  +3.01% mean  +1.27% hit 83% | control med +0.11% hit 55%
    LQD-IEF 2020-23: n   1 med  +1.10% p10  +1.10% p90  +1.10% mean  +1.10% hit 100% | control med +0.16% hit 56%
    LQD-IEF 2024+  : n 0 | control med +0.11% hit 56%
    dates: 2008-12-30, 2011-03-02, 2013-09-30, 2015-10-30, 2016-03-01, 2019-01-30, 2023-11-30
monthly coverage by year (months, outflow months): {2007: '12/1', 2008: '12/4', 2009: '12/0', 2010: '12/2', 2011: '12/2', 2012: '12/0', 2013: '12/7', 2014: '12/3', 2015: '12/5', 2016: '12/3', 2017: '7/0', 2018: '12/3', 2019: '12/0', 2020: '5/2', 2023: '12/6', 2024: '12/1', 2025: '12/2', 2026: '10/3'}

== monthly: every month inside a run of >= 2 outflow months: 25 events
    HYG     <2020  : n  19 med  +0.82% p10  -1.16% p90  +3.91% mean  +1.47% hit 84% | control med +0.63% hit 54%
    HYG     2020-23: n   3 med  +3.19% p10  -1.14% p90  +4.47% mean  +1.92% hit 67% | control med +0.37% hit 59%
    HYG     2024+  : n   3 med  +0.45% p10  -0.04% p90  +1.56% mean  +0.71% hit 67% | control med +0.52% hit 70%
    LQD     <2020  : n  19 med  +0.82% p10  -0.62% p90  +2.87% mean  +1.16% hit 79% | control med +0.46% hit 64%
    LQD     2020-23: n   3 med  +4.87% p10  +2.48% p90  +6.67% mean  +4.63% hit 100% | control med -0.07% hit 49%
    LQD     2024+  : n   3 med  +0.24% p10  -1.37% p90  +1.71% mean  +0.18% hit 67% | control med +0.37% hit 59%
    HYG-IEF <2020  : n  19 med  +1.37% p10  -1.99% p90  +4.17% mean  +1.14% hit 74% | control med +0.35% hit 48%
    HYG-IEF 2020-23: n   3 med  -0.58% p10  -2.11% p90  +0.27% mean  -0.86% hit 33% | control med +0.79% hit 67%
    HYG-IEF 2024+  : n   3 med  +0.24% p10  +0.05% p90  +1.09% mean  +0.51% hit 100% | control med +0.42% hit 60%
    LQD-IEF <2020  : n  19 med  +0.70% p10  -1.05% p90  +2.76% mean  +0.84% hit 74% | control med +0.11% hit 55%
    LQD-IEF 2020-23: n   3 med  +1.62% p10  +1.21% p90  +2.58% mean  +1.85% hit 100% | control med +0.16% hit 56%
    LQD-IEF 2024+  : n   3 med  -0.21% p10  -0.29% p90  +0.34% mean  -0.01% hit 33% | control med +0.11% hit 56%

== monthly: every month with inflows (comparison): 158 events
    HYG     <2020  : n 118 med  +0.60% p10  -2.15% p90  +2.85% mean  +0.28% hit 63% | control med +0.63% hit 54%
    HYG     2020-23: n  10 med  +1.08% p10  -2.52% p90  +2.30% mean  -0.22% hit 60% | control med +0.37% hit 59%
    HYG     2024+  : n  28 med  +0.70% p10  -0.78% p90  +1.59% mean  +0.43% hit 71% | control med +0.52% hit 70%
    LQD     <2020  : n 120 med  +0.51% p10  -1.42% p90  +2.44% mean  +0.32% hit 57% | control med +0.46% hit 64%
    LQD     2020-23: n  10 med  +1.26% p10  -3.46% p90  +3.58% mean  +0.40% hit 70% | control med -0.07% hit 49%
    LQD     2024+  : n  28 med  +0.59% p10  -2.50% p90  +2.09% mean  +0.22% hit 71% | control med +0.37% hit 59%
    HYG-IEF <2020  : n 118 med  -0.03% p10  -3.47% p90  +3.23% mean  -0.14% hit 48% | control med +0.35% hit 48%
    HYG-IEF 2020-23: n  10 med  +1.29% p10  -6.02% p90  +1.99% mean  -1.12% hit 60% | control med +0.79% hit 67%
    HYG-IEF 2024+  : n  28 med  +0.19% p10  -1.03% p90  +1.52% mean  +0.20% hit 61% | control med +0.42% hit 60%
    LQD-IEF <2020  : n 120 med  -0.13% p10  -1.55% p90  +1.60% mean  -0.09% hit 43% | control med +0.11% hit 55%
    LQD-IEF 2020-23: n  10 med  -0.04% p10  -2.86% p90  +2.52% mean  -0.50% hit 50% | control med +0.16% hit 56%
    LQD-IEF 2024+  : n  28 med  +0.04% p10  -0.71% p90  +0.59% mean  -0.01% hit 57% | control med +0.11% hit 56%

weekly mf bond_total: 209 weeks, 172 with the previous week present

== weekly: 3th consecutive week of mutual-fund bond outflows: 4 events
    HYG     <2020  : n   3 med  -0.21% p10  -0.33% p90  +2.19% mean  +0.74% hit 33% | control med +0.63% hit 54%
    HYG     2020-23: n 0 | control med +0.37% hit 59%
    HYG     2024+  : n   1 med  +0.96% p10  +0.96% p90  +0.96% mean  +0.96% hit 100% | control med +0.52% hit 70%
    LQD     <2020  : n   3 med  +1.93% p10  -0.58% p90  +3.02% mean  +1.34% hit 67% | control med +0.46% hit 64%
    LQD     2020-23: n 0 | control med -0.07% hit 49%
    LQD     2024+  : n   1 med  +2.74% p10  +2.74% p90  +2.74% mean  +2.74% hit 100% | control med +0.37% hit 59%
    HYG-IEF <2020  : n   3 med  +1.25% p10  -3.25% p90  +1.35% mean  -0.59% hit 67% | control med +0.35% hit 48%
    HYG-IEF 2020-23: n 0 | control med +0.79% hit 67%
    HYG-IEF 2024+  : n   1 med  -2.25% p10  -2.25% p90  -2.25% mean  -2.25% hit 0% | control med +0.42% hit 60%
    LQD-IEF <2020  : n   3 med  +0.41% p10  -0.62% p90  +0.49% mean  +0.01% hit 67% | control med +0.11% hit 55%
    LQD-IEF 2020-23: n 0 | control med +0.16% hit 56%
    LQD-IEF 2024+  : n   1 med  -0.47% p10  -0.47% p90  -0.47% mean  -0.47% hit 0% | control med +0.11% hit 56%
    dates: 2011-08-24, 2013-08-21, 2013-10-23, 2026-10-07

== weekly: 4th consecutive week of mutual-fund bond outflows: 3 events
    HYG     <2020  : n   2 med  +0.96% p10  +0.53% p90  +1.39% mean  +0.96% hit 100% | control med +0.63% hit 54%
    HYG     2020-23: n 0 | control med +0.37% hit 59%
    HYG     2024+  : n   1 med  +1.23% p10  +1.23% p90  +1.23% mean  +1.23% hit 100% | control med +0.52% hit 70%
    LQD     <2020  : n   2 med  +0.47% p10  -0.07% p90  +1.01% mean  +0.47% hit 50% | control med +0.46% hit 64%
    LQD     2020-23: n 0 | control med -0.07% hit 49%
    LQD     2024+  : n   1 med  +1.66% p10  +1.66% p90  +1.66% mean  +1.66% hit 100% | control med +0.37% hit 59%
    HYG-IEF <2020  : n   2 med  +0.70% p10  +0.18% p90  +1.22% mean  +0.70% hit 100% | control med +0.35% hit 48%
    HYG-IEF 2020-23: n 0 | control med +0.79% hit 67%
    HYG-IEF 2024+  : n   1 med  -0.49% p10  -0.49% p90  -0.49% mean  -0.49% hit 0% | control med +0.42% hit 60%
    LQD-IEF <2020  : n   2 med  +0.21% p10  -0.20% p90  +0.63% mean  +0.21% hit 50% | control med +0.11% hit 55%
    LQD-IEF 2020-23: n 0 | control med +0.16% hit 56%
    LQD-IEF 2024+  : n   1 med  -0.06% p10  -0.06% p90  -0.06% mean  -0.06% hit 0% | control med +0.11% hit 56%
    dates: 2013-08-28, 2013-10-30, 2026-10-14
```
