# Idea 97: DTS defense vendor payments -> ITA

**Verdict: REFUTED.** Idea 97: year-over-year growth in Daily Treasury Statement defense vendor payments as a signal for the defense ETF (ITA).

- Signal: the 20-session sum of payments vs the same window a year earlier, known one session after the record date.
  - Series: "Defense Vendor Payments (EFT)" for 2006-2023, then "Dept of Defense (DoD) - misc" from 2024-10. The DTS changed its categories in 2023-10, so there are no data for 2023-10 .. 2024-10 and the two series differ in scope.
  - Sampled every 20th session. ITA history from 2006 (EODHD daily).
- Rank correlation of the signal with ITA minus SPY:
  - Before 2020: +0.02 at 20 sessions, -0.10 at 60 sessions (n 166).
  - 2020+: +0.23 at 20 sessions, +0.04 at 60 sessions (n 75).
- ITA minus SPY over 20 sessions, top third vs bottom third (cuts from 2006-19):
  - Before 2020: median +0.59% vs +0.17% (hit 54% vs 55%, n 56 each). Unconditional +0.52%.
  - 2020-23: +1.62% (hit 73%, n 15) vs -1.27% (n 12).
  - 2024+: +0.82% (hit 53%, n 15) vs -3.25% (n 3). Unconditional +0.83%.
- ITA minus SPY over 60 sessions, top third: before 2020 +0.43% vs bottom +0.84%; 2024+ +2.06% (p10 -17%).
- The only spread is in 2020-23. Fourteen years before 2020 show nothing, and in 2024+ the top third equals the unconditional drift.
- Variants tried: terciles at 20 and 60 sessions, raw and minus SPY.

## Output

```
y/y series: 4793 days 2006-10-30 .. 2026-12-23; gap 2023-10 .. 2024-10 (series change)
2006-19 tercile cuts: -2.9% / +6.7%
  r20 <2020   | top third: n  56 med  +1.06% p10  -9.20% p90  +5.18% mean  -0.51% hit 55% | bottom third: n  56 med  +1.98% p10  -3.50% p90  +5.85% mean  +0.92% hit 61% | all med +2.16%
  r20 2020-23 | top third: n  15 med  +4.50% p10  -6.53% p90  +8.45% mean  +2.98% hit 73% | bottom third: n  12 med  -1.35% p10  -7.06% p90  +5.88% mean  -1.85% hit 50% | all med +0.91%
  r20 2024+   | top third: n  15 med  -0.90% p10  -6.65% p90 +12.49% mean  +1.25% hit 47% | bottom third: n   3 med  -0.11% p10  -2.33% p90  +3.49% mean  +0.46% hit 33% | all med +0.73%
  x20 <2020   | top third: n  56 med  +0.59% p10  -4.05% p90  +3.66% mean  -0.11% hit 54% | bottom third: n  56 med  +0.17% p10  -2.03% p90  +2.84% mean  +0.25% hit 55% | all med +0.52%
  x20 2020-23 | top third: n  15 med  +1.62% p10  -4.59% p90  +8.24% mean  +1.84% hit 73% | bottom third: n  12 med  -1.27% p10  -5.11% p90  +3.33% mean  -1.17% hit 42% | all med +0.09%
  x20 2024+   | top third: n  15 med  +0.82% p10  -6.14% p90  +8.61% mean  +1.23% hit 53% | bottom third: n   3 med  -3.25% p10  -3.49% p90  +2.37% mean  -1.01% hit 33% | all med +0.83%
  r60 <2020   | top third: n  56 med  +3.42% p10 -13.59% p90 +10.85% mean  +0.41% hit 66% | bottom third: n  56 med  +6.35% p10  -3.60% p90 +12.63% mean  +5.07% hit 75% | all med +5.51%
  r60 2020-23 | top third: n  15 med  +0.43% p10  -9.09% p90  +8.91% mean  -0.63% hit 67% | bottom third: n  12 med  +2.69% p10  -5.44% p90 +10.65% mean  +0.26% hit 58% | all med +2.66%
  r60 2024+   | top third: n  13 med  -1.32% p10 -14.96% p90 +16.45% mean  +1.64% hit 38% | bottom third: n   3 med +10.54% p10  +3.12% p90 +11.35% mean  +7.79% hit 100% | all med +8.07%
  x60 <2020   | top third: n  56 med  +0.43% p10  -5.75% p90  +5.82% mean  +0.35% hit 54% | bottom third: n  56 med  +0.84% p10  -2.81% p90  +7.14% mean  +1.73% hit 64% | all med +0.86%
  x60 2020-23 | top third: n  15 med  +0.35% p10 -13.38% p90  +9.38% mean  -0.42% hit 53% | bottom third: n  12 med  -3.06% p10  -6.07% p90  +7.77% mean  -2.74% hit 25% | all med -0.81%
  x60 2024+   | top third: n  13 med  +2.06% p10 -17.44% p90 +11.86% mean  -0.43% hit 54% | bottom third: n   3 med  +5.43% p10  -1.48% p90  +8.81% mean  +3.96% hit 67% | all med +2.56%
  rank corr signal vs x20 <2020: +0.02; vs x60 -0.10 (n 166)
  rank corr signal vs x20 2020+: +0.23; vs x60 +0.04 (n 75)
```
