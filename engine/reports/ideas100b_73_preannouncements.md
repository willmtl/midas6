# Idea 73: earnings preannouncement bursts (8-K Item 2.02)

**Verdict: REFUTED.** Idea 73: a burst of earnings preannouncements (unusual 8-K Item 2.02 filings in the last 21 days of a quarter) as a risk-off signal.

- Data: 331,076 Item 2.02 8-Ks from 7,035 filers, 2004-2026, from EDGAR full-text search. Cached at engine/.cache/studies/ideas100b_8k_202.parquet.
- Q1 is an artifact: 35-60 filings per 1000 active filers every year, because small caps file annual results then. The tests drop Q1 and also use the year-over-year change of the rate.
- Market proxy is DIA, because the cached QQQ history splice before 2016 is broken.
- The sign is the opposite of the hypothesis. High-preannouncement quarters are followed by better returns, not worse:
  - Year-over-year change, top half vs bottom half, DIA over the next 63 sessions: before 2020, median +5.5% (hit 81%, n 21) vs +0.8%. 2020-23: +9.6% vs -1.5%. 2024+: +5.1% vs -0.6% (n 3-6).
  - Rank correlation between the rate and DIA over the next 63 sessions: -0.10 before 2020, +0.56 from 2020 on. The sign is unstable too.
- Stack de-risk gates (4 variants: the level or the year-over-year change, top quarter, stack at 50% for 21 or 63 sessions). None beats the main strategy (67.3 / 2.97, ex top 10 days 55.0):
  - Level, 21 sessions: refit 65.4 / 2.98, OOS 54.6 / 2.82, ex top 10 days 53.5.
  - Level, 63 sessions: 61.7 / 2.99.
  - Change, 21 sessions: 64.9 / 3.00, OOS 54.0 / 2.88.
  - Change, 63 sessions: 58.2 / 2.99.
  - The Sharpe gains are 0.02-0.03, all from cutting exposure, and every variant gives up CAGR.

## Output

```
shell shorts book: peak gross 1.66 since 2020 (sleeve scaled to 1 at that peak)
row                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year [2020, 2021, 2022, 2023, 2024, 2025, 2026]
stack alone                         42.1% 2.56 -11.0% | IS  42.9% 2.70  -7.0% | OOS  41.1% 2.40  -9.3% | ex-2020  38.2% 2.45 | ex best 10 days  34.3% 2.29 | +73% +15% +60% +34% +4% +62% +67%
MAIN (max CAGR, IS Sharpe >= 3.1)   67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%
Item 2.02 8-Ks: 331076, CIKs 7035, 2004-08-23 .. 2026-12-15
  per year: 2004:2688 2005:10216 2006:10615 2007:11197 2008:11681 2009:11736 2010:11986 2011:12515 2012:13219 2013:13978 2014:15292 2015:16491 2016:17129 2017:17105 2018:16981 2019:16641 2020:17213 2021:18016 2022:18505 2023:18006 2024:17258 2025:16664 2026:15944

quarters with >= 200 active filers: 87  (2005-03-31 .. 2026-09-30)
  rate per 1000 by quarter: 2005Q1:43.7 2005Q2:15.9 2005Q3:9.2 2005Q4:14.6 2006Q1:42.6 2006Q2:8.0 2006Q3:11.2 2006Q4:11.5 2007Q1:49.6 2007Q2:10.8 2007Q3:10.2 2007Q4:11.6 2008Q1:45.9 2008Q2:7.1 2008Q3:8.2 2008Q4:9.3 2009Q1:50.1 2009Q2:8.5 2009Q3:8.1 2009Q4:7.4 2010Q1:39.2 2010Q2:3.6 2010Q3:7.9 2010Q4:5.3 2011Q1:33.9 2011Q2:8.7 2011Q3:8.9 2011Q4:5.1 2012Q1:37.3 2012Q2:5.3 2012Q3:7.8 2012Q4:6.5 2013Q1:48.4 2013Q2:5.1 2013Q3:6.2 2013Q4:5.8 2014Q1:40.7 2014Q2:7.6 2014Q3:6.6 2014Q4:5.6 2015Q1:44.0 2015Q2:5.3 2015Q3:9.4 2015Q4:6.4 2016Q1:38.5 2016Q2:4.8 2016Q3:5.3 2016Q4:8.0 2017Q1:41.5 2017Q2:7.8 2017Q3:5.9 2017Q4:7.6 2018Q1:48.9 2018Q2:6.7 2018Q3:5.0 2018Q4:5.2 2019Q1:51.0 2019Q2:5.2 2019Q3:5.0 2019Q4:5.0 2020Q1:56.3 2020Q2:15.8 2020Q3:7.5 2020Q4:4.8 2021Q1:48.6 2021Q2:6.1 2021Q3:6.5 2021Q4:3.7 2022Q1:50.5 2022Q2:5.6 2022Q3:6.4 2022Q4:5.7 2023Q1:58.2 2023Q2:5.3 2023Q3:6.9 2023Q4:3.7 2024Q1:58.3 2024Q2:6.4 2024Q3:5.7 2024Q4:5.6 2025Q1:58.6 2025Q2:7.8 2025Q3:5.2 2025Q4:2.0 2026Q1:43.3 2026Q2:3.8 2026Q3:4.1
  Q1 rate is the small-cap annual-results season (35-60 per 1000 every year); the tests below drop Q1 and also use the y/y change

== signal rate: pre-2020 median 7.36, top quarter 8.67
  q21 <2020   high n 22 med +1.22% hit  59% | low n 23 med +2.12% hit  65% | top-quarter n 11 med +1.87% min -9.37%
  q21 2020-23 high n  2 med -0.92% hit  50% | low n 10 med +2.10% hit  80% | top-quarter n  1 med +2.10% min +2.10%
  q21 2024+   high n  1 med +0.93% hit 100% | low n  7 med +2.79% hit  71% | top-quarter n  0 med  +nan% min  +nan%
  q63 <2020   high n 22 med +3.04% hit  68% | low n 23 med +5.44% hit  74% | top-quarter n 11 med +2.58% min -8.92%
  q63 2020-23 high n  2 med +8.01% hit 100% | low n 10 med +2.65% hit  60% | top-quarter n  1 med +6.42% min +6.42%
  q63 2024+   high n  1 med +5.08% hit 100% | low n  6 med -0.60% hit  50% | top-quarter n  0 med  +nan% min  +nan%
  s21 2020-23 high n  2 med +3.84% hit 100% | low n 10 med +0.30% hit  60% | top-quarter n  1 med +5.71% min +5.71%
  s21 2024+   high n  1 med +2.57% hit 100% | low n  7 med +2.48% hit  71% | top-quarter n  0 med  +nan% min  +nan%
  s63 2020-23 high n  2 med +10.18% hit 100% | low n 10 med +4.93% hit 100% | top-quarter n  1 med +18.93% min +18.93%
  s63 2024+   high n  1 med +11.43% hit 100% | low n  6 med +5.10% hit  83% | top-quarter n  0 med  +nan% min  +nan%
  rank corr rate vs q63: pre-2020 -0.10, 2020+ +0.56; vs s63 2020+ +0.20

== signal chg: pre-2020 median -0.29, top quarter 0.80
  q21 <2020   high n 21 med +2.52% hit  67% | low n 21 med +0.97% hit  57% | top-quarter n 11 med +2.87% min -7.23%
  q21 2020-23 high n  6 med +1.22% hit  67% | low n  6 med +2.45% hit  83% | top-quarter n  3 med +2.10% min -3.93%
  q21 2024+   high n  3 med +4.16% hit 100% | low n  5 med +2.72% hit  60% | top-quarter n  3 med +4.16% min +0.93%
  q63 <2020   high n 21 med +5.52% hit  81% | low n 21 med +0.80% hit  57% | top-quarter n 11 med +4.96% min -10.05%
  q63 2020-23 high n  6 med +9.61% hit 100% | low n  6 med -1.47% hit  33% | top-quarter n  3 med +6.42% min +1.38%
  q63 2024+   high n  3 med +5.08% hit  67% | low n  4 med -0.60% hit  50% | top-quarter n  3 med +5.08% min -4.77%
  s21 2020-23 high n  6 med +1.24% hit  67% | low n  6 med +0.59% hit  67% | top-quarter n  3 med +1.96% min -0.67%
  s21 2024+   high n  3 med +2.57% hit  67% | low n  5 med +2.48% hit  80% | top-quarter n  3 med +2.57% min -4.80%
  s63 2020-23 high n  6 med +11.18% hit 100% | low n  6 med +3.69% hit 100% | top-quarter n  3 med +8.02% min +1.43%
  s63 2024+   high n  3 med +10.04% hit  67% | low n  4 med +5.10% hit 100% | top-quarter n  3 med +10.04% min -4.26%
  rank corr chg vs q63: pre-2020 +0.13, 2020+ +0.39; vs s63 2020+ +0.25
  quarters flagged 2020+: 2020Q2

== 73 rate top quarter -> stack 50% for 21 sessions: stack on 99% avg exposure, 1% of days cut, 3 changes
  gated stack alone [20 bp/chg]     40.9% 2.56 -11.0% | IS  40.7% 2.72  -7.0% | OOS  41.1% 2.40  -9.3% | ex-2020  38.2% 2.45 | ex best 10 days  33.4% 2.30 | +62% +15% +60% +34% +4% +62% +67%
  main weights, gated stack [20 bp/chg]  66.5% 2.95 -12.5% | IS  75.7% 3.07  -8.9% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  54.3% 2.69 | +148% +26% +70% +90% +36% +70% +62%
  refit mix, gated stack [20 bp/chg]  65.4% 2.98 -12.1% | IS  74.2% 3.10  -8.5% | OOS  54.6% 2.82 -12.1% | ex-2020  56.4% 2.83 | ex best 10 days  53.5% 2.72 | +145% +25% +69% +88% +35% +69% +62%
    overlays: shares 70%, buyback 20%, bull call 4%, btc sleeve gated 18%, btc sleeve 18%, btc capitulation 44%
  refit mix, gated stack [2 bp/chg]  65.6% 2.98 -12.3% | IS  74.5% 3.10  -8.7% | OOS  54.9% 2.81 -12.3% | ex-2020  56.9% 2.83 | ex best 10 days  53.8% 2.72 | +143% +25% +70% +90% +35% +70% +62%
  quarters flagged 2020+: 2020Q2

== 73 rate top quarter -> stack 50% for 63 sessions: stack on 97% avg exposure, 6% of days cut, 3 changes
  gated stack alone [20 bp/chg]     38.2% 2.51 -11.0% | IS  36.0% 2.66  -7.0% | OOS  41.1% 2.40  -9.3% | ex-2020  38.2% 2.45 | ex best 10 days  30.9% 2.24 | +38% +15% +60% +34% +4% +62% +67%
  main weights, gated stack [20 bp/chg]  64.6% 2.92 -12.5% | IS  72.2% 3.02  -8.9% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  52.6% 2.66 | +126% +26% +70% +90% +36% +70% +62%
  refit mix, gated stack [20 bp/chg]  61.7% 2.99 -11.8% | IS  68.1% 3.10  -8.5% | OOS  53.9% 2.84 -11.8% | ex-2020  55.5% 2.87 | ex best 10 days  50.9% 2.73 | +114% +24% +69% +85% +32% +70% +63%
    overlays: shares 68%, buyback 20%, bull call 4%, btc sleeve gated 14%, btc sleeve 18%, btc capitulation 42%
  refit mix, gated stack [2 bp/chg]  61.9% 2.99 -11.8% | IS  68.4% 3.10  -8.5% | OOS  54.0% 2.84 -11.8% | ex-2020  55.6% 2.87 | ex best 10 days  51.0% 2.73 | +115% +24% +69% +85% +32% +71% +63%
  quarters flagged 2020+: 2020Q2, 2020Q3, 2022Q4, 2024Q2, 2024Q4, 2025Q2

== 73 chg top quarter -> stack 50% for 21 sessions: stack on 96% avg exposure, 7% of days cut, 13 changes
  gated stack alone [20 bp/chg]     40.4% 2.59 -11.0% | IS  40.4% 2.71  -7.0% | OOS  40.4% 2.45  -8.4% | ex-2020  37.9% 2.49 | ex best 10 days  32.9% 2.32 | +59% +15% +60% +34% +7% +56% +67%
  main weights, gated stack [20 bp/chg]  66.1% 2.97 -12.5% | IS  75.4% 3.06  -8.9% | OOS  54.8% 2.86 -12.5% | ex-2020  57.2% 2.84 | ex best 10 days  53.9% 2.71 | +146% +26% +70% +91% +39% +65% +62%
  refit mix, gated stack [20 bp/chg]  64.9% 3.00 -12.1% | IS  74.0% 3.10  -8.6% | OOS  54.0% 2.88 -12.1% | ex-2020  56.2% 2.86 | ex best 10 days  53.2% 2.74 | +143% +25% +69% +87% +37% +64% +62%
    overlays: shares 72%, buyback 20%, bull call 4%, btc sleeve gated 16%, btc sleeve 20%, btc capitulation 42%
  refit mix, gated stack [2 bp/chg]  65.1% 3.00 -12.1% | IS  74.0% 3.10  -8.5% | OOS  54.3% 2.89 -12.1% | ex-2020  56.3% 2.86 | ex best 10 days  53.3% 2.75 | +143% +25% +68% +89% +38% +65% +62%
  quarters flagged 2020+: 2020Q2, 2020Q3, 2022Q4, 2024Q2, 2024Q4, 2025Q2

== 73 chg top quarter -> stack 50% for 63 sessions: stack on 88% avg exposure, 25% of days cut, 13 changes
  gated stack alone [20 bp/chg]     35.5% 2.48 -11.0% | IS  34.3% 2.59  -7.0% | OOS  37.2% 2.38  -8.4% | ex-2020  35.3% 2.42 | ex best 10 days  28.4% 2.20 | +37% +15% +60% +29% +6% +45% +67%
  main weights, gated stack [20 bp/chg]  62.4% 2.90 -12.5% | IS  71.0% 2.98  -8.9% | OOS  52.0% 2.80 -12.5% | ex-2020  55.1% 2.78 | ex best 10 days  50.6% 2.63 | +125% +26% +70% +86% +39% +56% +62%
  refit mix, gated stack [20 bp/chg]  58.2% 2.99 -11.7% | IS  65.1% 3.10  -8.5% | OOS  49.7% 2.85 -11.7% | ex-2020  52.2% 2.89 | ex best 10 days  48.0% 2.74 | +108% +24% +70% +76% +32% +56% +63%
    overlays: shares 68%, buyback 20%, bull call 4%, btc sleeve gated 12%, btc sleeve 18%, btc capitulation 36%
  refit mix, gated stack [2 bp/chg]  58.2% 3.01 -11.6% | IS  64.8% 3.10  -8.5% | OOS  50.1% 2.88 -11.6% | ex-2020  52.5% 2.90 | ex best 10 days  48.0% 2.75 | +105% +23% +70% +78% +32% +58% +63%
```
