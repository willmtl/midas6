# Idea 99: SPR release end -> XLE / USO

**Verdict: NEAR-MISS (7 episodes, cannot be confirmed).** Idea 99: buy energy (XLE / USO) when a Strategic Petroleum Reserve release ends.

- Data: EIA weekly SPR stocks, WCSSTUS1, 1982-2026. Fetched for this pass and parsed into engine/.cache/eia/WCSSTUS1.parquet. Known 5 days after the week-ending date.
- Episode = 4+ consecutive weekly draws of more than 0.5 Mbbl, totalling 10 Mbbl or more. Release end = the first week without a draw.
  - 8 episodes since 2005, 7 of them complete: 2005, 2011, 2021 (twice), the 2022 221 Mbbl release, 2023, and 2026-04..09.
  - A new release has been running since 2026-11-06. That gives a live paper test when it ends.
- XLE over the 20 sessions after the end becomes known:
  - Per episode: +7.0%, +6.2%, -1.5%, +8.0%, 0.0%, +5.4%, +6.3%.
  - Minus SPY: +3.8%, +2.3%, -3.2%, +12.6%, -5.8%, +5.5%, +3.9%. Five of 7 positive, median +3.8%.
  - Medians: 2020+ +5.44% (n 5, hit 60%) vs the all-days median of +1.59%. Before 2020: +6.61% (n 2).
- 60 sessions after the end:
  - XLE 2020+: median +2.23% vs all-days +4.08%. The edge does not last.
  - USO 2020+: median +9.0% (hit 80%) vs +2.3%, but USO over 20 sessions is -0.7% (hit 40%).
- Buying at the release start instead: XLE over 20 sessions was -10.2% before 2020 (n 2) and +6.7% from 2020 on. Inconsistent.
- Read: a plausible 20-session pop in energy after releases end, but 7 events and mixed results across instruments and horizons. Paper-trade the end of the 2026-11 release. No stack-mix test, because events are about once every 2-3 years.
- Variants tried: release end vs start, 20 and 60 sessions, XLE / USO / XOP, raw and minus SPY.

## Output

```
SPR weekly: 2308 weeks 1982-08-20 .. 2026-12-18, last 259,447 kbbl
release episodes since 2005 (>= 4 draw weeks, >= 10 Mbbl): 8
     start        end  weeks  mbbl  EXLE20  EXLEx20  EXLE60  EUSO20  EUSOx20  EUSO60  EXOP20  EXOPx20  EXOP60
2005-09-09 2005-11-11      9  16.0   0.070    0.038   0.058     NaN      NaN     NaN     NaN      NaN     NaN
2011-07-22 2011-09-16      8  30.6   0.062    0.023   0.045   0.012   -0.027   0.098   0.045    0.007   0.004
2021-04-09 2021-07-09     13  16.5  -0.015   -0.032   0.093  -0.028   -0.045   0.114  -0.048   -0.065   0.180
2021-09-10 2022-01-07     17  27.6   0.080    0.126   0.267   0.086    0.132   0.258   0.003    0.049   0.279
2022-01-14 2023-01-13     52 221.8  -0.000   -0.058  -0.004  -0.007   -0.064   0.037   0.009   -0.048  -0.011
2023-04-07 2023-07-07     13  24.0   0.054    0.055   0.022   0.107    0.107   0.090   0.111    0.112   0.031
2026-04-03 2026-09-11     23 129.7   0.063    0.039  -0.029  -0.017   -0.040  -0.127   0.036    0.012  -0.127
2026-11-06        NaT      7  22.7     NaN      NaN     NaN     NaN      NaN     NaN     NaN      NaN     NaN
  EXLE20   <2020 : n   2 med  +6.61% p10  +6.28% p90  +6.93% mean  +6.61% hit 100% | all-days med +1.07% hit 57%
  EXLE20   2020+ : n   5 med  +5.44% p10  -0.89% p90  +7.30% mean  +3.64% hit 60% | all-days med +1.59% hit 58%
  EXLE60   <2020 : n   2 med  +5.14% p10  +4.63% p90  +5.65% mean  +5.14% hit 100% | all-days med +1.95% hit 59%
  EXLE60   2020+ : n   5 med  +2.23% p10  -1.91% p90 +19.77% mean  +6.99% hit 60% | all-days med +4.08% hit 61%
  SXLE20   <2020 : n   2 med -10.16% p10 -13.98% p90  -6.33% mean -10.16% hit 0% | all-days med +1.07% hit 57%
  SXLE20   2020+ : n   5 med  +6.66% p10  -5.70% p90 +10.81% mean  +3.36% hit 60% | all-days med +1.59% hit 58%
  EUSO20   <2020 : n   1 med  +1.18% p10  +1.18% p90  +1.18% mean  +1.18% hit 100% | all-days med +0.20% hit 46%
  EUSO20   2020+ : n   5 med  -0.70% p10  -2.36% p90  +9.82% mean  +2.81% hit 40% | all-days med +1.40% hit 55%
  EUSO60   <2020 : n   1 med  +9.75% p10  +9.75% p90  +9.75% mean  +9.75% hit 100% | all-days med +0.82% hit 48%
  EUSO60   2020+ : n   5 med  +9.02% p10  -6.14% p90 +20.04% mean  +7.44% hit 80% | all-days med +2.32% hit 56%
  SUSO20   <2020 : n   1 med -12.88% p10 -12.88% p90 -12.88% mean -12.88% hit 0% | all-days med +0.20% hit 46%
  SUSO20   2020+ : n   5 med  +5.07% p10  -5.03% p90  +9.48% mean  +3.27% hit 80% | all-days med +1.40% hit 55%
  EXOP20   <2020 : n   1 med  +4.51% p10  +4.51% p90  +4.51% mean  +4.51% hit 100% | all-days med +0.77% hit 48%
  EXOP20   2020+ : n   5 med  +0.95% p10  -2.76% p90  +8.09% mean  +2.22% hit 80% | all-days med +1.58% hit 56%
  EXOP60   <2020 : n   1 med  +0.43% p10  +0.43% p90  +0.43% mean  +0.43% hit 100% | all-days med +1.22% hit 49%
  EXOP60   2020+ : n   5 med  +3.11% p10  -8.04% p90 +23.93% mean  +7.04% hit 60% | all-days med +2.89% hit 56%
  SXOP20   <2020 : n   1 med -20.20% p10 -20.20% p90 -20.20% mean -20.20% hit 0% | all-days med +0.77% hit 48%
  SXOP20   2020+ : n   5 med  +1.49% p10  -7.02% p90 +11.91% mean  +2.18% hit 60% | all-days med +1.58% hit 56%
```
