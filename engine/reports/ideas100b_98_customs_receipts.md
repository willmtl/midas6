# Idea 98: DTS customs receipts -> retail

**Verdict: REFUTED.** Idea 98: a jump in Daily Treasury Statement customs receipts (tariff revenue) as a signal against import-heavy retail.

- Signal: the 20-session sum of customs deposits vs the same window a year earlier, spliced across the three DTS category names (2006-2026). Known one session after the record date. Sampled every 20th session.
- Year-end year-over-year values: 2018 +78%, 2021 +25%, 2025 +263%.
- XRT minus SPY over the next 20 sessions, median:
  - Before 2020: top third -0.05% vs bottom third +0.07% (n 56 each). Jump above +25%: -1.49% (hit 38%, n 26). Unconditional +0.11%.
  - 2020-23: top -1.14% (hit 36%) vs bottom +3.80%. Jump: +0.64%.
  - 2024+: top -0.75% vs bottom -0.17%. Jump: -0.68%, which equals the unconditional -0.68%.
  - Rank correlation: -0.05 before 2020, -0.16 from 2020 on.
- XLY minus SPY (XLY history only from 2017):
  - 2024+: top -1.39% (hit 23%) vs bottom +0.99%. Unconditional -1.13%.
  - Rank correlation from 2020: -0.30.
- The sign points the way the hypothesis says from 2020 on, but most of it is the unconditional retail underperformance of 2024-26, and the 2018 tariff episode before 2020 shows nothing.
- There is also no long-only trade: avoiding XRT matters only if XRT is held, and the stack does not hold it.
- Variants tried: terciles and the jump above +25%, on XRT and XLY.

## Output

```
customs y/y: 5062 days 2006-10-30 .. 2026-12-23
  y/y at each year end: {2006: '+8%', 2007: '+0%', 2008: '-8%', 2009: '-4%', 2010: '+36%', 2011: '-5%', 2012: '+33%', 2013: '-17%', 2014: '+2%', 2015: '+1%', 2016: '+0%', 2017: '+10%', 2018: '+78%', 2019: '+10%', 2020: '-3%', 2021: '+25%', 2022: '-13%', 2023: '-10%', 2024: '+12%', 2025: '+263%', 2026: '-11%'}
2006-19 tercile cuts: +1.9% / +9.8%
  XRT-SPY 20d <2020   | top third: n  56 med  -0.05% p10  -4.20% p90  +3.94% mean  -0.11% hit 50% | bottom third: n  56 med  +0.07% p10  -4.74% p90  +5.99% mean  +0.55% hit 50% | jump >+25%: n  26 med  -1.49% p10  -5.19% p90  +4.83% mean  -0.71% hit 38% | all med +0.11%
  XRT-SPY 20d 2020-23 | top third: n  22 med  -1.14% p10  -6.72% p90  +4.71% mean  -1.38% hit 36% | bottom third: n  23 med  +3.80% p10  -3.60% p90  +9.89% mean  +2.69% hit 61% | jump >+25%: n  10 med  +0.64% p10  -4.27% p90  +4.75% mean  +0.20% hit 60% | all med -0.32%
  XRT-SPY 20d 2024+   | top third: n  22 med  -0.75% p10  -7.21% p90  +3.29% mean  -1.09% hit 36% | bottom third: n  13 med  -0.17% p10  -2.87% p90  +6.25% mean  +0.72% hit 46% | jump >+25%: n  17 med  -0.68% p10  -6.38% p90  +3.83% mean  -1.04% hit 35% | all med -0.68%
  rank corr signal vs XRT-SPY <2020: -0.05 (n 166)
  rank corr signal vs XRT-SPY 2020+: -0.16 (n 88)
  XLY-SPY 20d <2020   | top third: n  24 med  +0.37% p10  -2.08% p90  +2.14% mean  +0.03% hit 54% | bottom third: n   6 med  -0.70% p10  -1.98% p90  +2.00% mean  -0.22% hit 50% | jump >+25%: n  17 med  -0.48% p10  -2.34% p90  +1.55% mean  -0.38% hit 47% | all med +0.15%
  XLY-SPY 20d 2020-23 | top third: n  22 med  -0.97% p10  -3.63% p90  +3.18% mean  -0.57% hit 41% | bottom third: n  23 med  +0.84% p10  -1.89% p90  +4.19% mean  +0.97% hit 65% | jump >+25%: n  10 med  -1.18% p10  -3.49% p90  +1.29% mean  -1.15% hit 30% | all med -0.03%
  XLY-SPY 20d 2024+   | top third: n  22 med  -1.39% p10  -3.52% p90  +2.65% mean  -0.92% hit 23% | bottom third: n  13 med  +0.99% p10  -5.42% p90  +3.93% mean  +0.15% hit 54% | jump >+25%: n  17 med  -1.28% p10  -2.94% p90  +1.39% mean  -1.09% hit 18% | all med -1.13%
  rank corr signal vs XLY-SPY <2020: -0.05 (n 166)
  rank corr signal vs XLY-SPY 2020+: -0.30 (n 88)
```
