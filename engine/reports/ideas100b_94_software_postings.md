# Idea 94: Indeed software job postings momentum

**Verdict: REFUTED.** Idea 94: momentum in Indeed software-development job postings as a monthly signal to tilt toward software (IGV) or QQQ.

- Data: FRED IHLIDXUSTPSOFTDEVE (Indeed Hiring Lab, 2020-02 on), with all postings (IHLIDXUS) as the relative version. Lagged 7 days. 78 month-ends.
- 3-month momentum vs the next 21 sessions:
  - Rank correlation with IGV minus QQQ: -0.07 for 2020-23, +0.04 for 2024+.
  - Rank correlation with QQQ: -0.05 / -0.12.
- Top vs bottom half, IGV minus QQQ, median:
  - 2020-23: +0.18% vs -0.32% (hit 59% vs 45%, n 22 each).
  - 2024+: +1.14% vs -1.29% (hit 53% vs 29%, n 17).
  - The 2024+ gap is a small-sample split with near-zero rank correlation. Postings fell almost without pause in 2022-23, so the level mostly tracks one regime.
- Weak postings did not mean a weak market:
  - QQQ after bottom-third months (2020-23) had a median of +4.0%, vs +1.8% after the rest. That is the opposite of a risk-off signal.
  - No bottom-third months occurred in 2024+ at the in-sample cut.
- Stack gate (stack at 50% for 21 sessions after a bottom-third month, one variant): refit 51.6 / 3.00, OOS 46.6 / 2.86, ex top 10 days 42.8, vs the main strategy at 67.3 / 2.97 and 55.0. It only cuts exposure. The relative-to-all-postings version (r3) gives the same picture.
- Variants tried: 2 signals (level momentum and momentum relative to all postings) x the median split, plus 1 gate.

## Output

```
shell shorts book: peak gross 1.66 since 2020 (sleeve scaled to 1 at that peak)
row                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year [2020, 2021, 2022, 2023, 2024, 2025, 2026]
stack alone                         42.1% 2.56 -11.0% | IS  42.9% 2.70  -7.0% | OOS  41.1% 2.40  -9.3% | ex-2020  38.2% 2.45 | ex best 10 days  34.3% 2.29 | +73% +15% +60% +34% +4% +62% +67%
MAIN (max CAGR, IS Sharpe >= 3.1)   67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%
months 78  2020-05-29 .. 2026-10-30

== signal m3: top half vs bottom half (median split within each period)
  2020-23 IGV     high n 22 med -0.40% hit  50% | low n 22 med +3.35% hit  68%
  2020-23 QQQ     high n 22 med +1.44% hit  59% | low n 22 med +3.81% hit  64%
  2020-23 IGV-QQQ high n 22 med +0.18% hit  59% | low n 22 med -0.32% hit  45%
  2024+   IGV     high n 17 med +1.97% hit  59% | low n 17 med +0.18% hit  53%
  2024+   QQQ     high n 17 med +0.95% hit  59% | low n 17 med +1.36% hit  71%
  2024+   IGV-QQQ high n 17 med +1.14% hit  53% | low n 17 med -1.29% hit  29%
  rank corr m3 vs IGV-QQQ: 2020-23 -0.07, 2024+ +0.04; vs QQQ -0.05 / -0.12
  bottom third (IS cut -0.123) 2020-23: QQQ n 15 med +4.00% vs rest +1.82%
  bottom third (IS cut -0.123) 2024+: QQQ n  0 med  +nan% vs rest +1.35%

== signal r3: top half vs bottom half (median split within each period)
  2020-23 IGV     high n 22 med +3.48% hit  59% | low n 22 med +0.57% hit  59%
  2020-23 QQQ     high n 22 med +2.43% hit  73% | low n 22 med +1.60% hit  50%
  2020-23 IGV-QQQ high n 22 med +0.14% hit  55% | low n 22 med +0.01% hit  50%
  2024+   IGV     high n 17 med +1.40% hit  53% | low n 17 med +0.78% hit  59%
  2024+   QQQ     high n 17 med +0.03% hit  53% | low n 17 med +1.40% hit  76%
  2024+   IGV-QQQ high n 17 med +0.55% hit  53% | low n 17 med -1.29% hit  29%
  rank corr r3 vs IGV-QQQ: 2020-23 -0.17, 2024+ +0.09; vs QQQ -0.05 / +0.05
  bottom third (IS cut -0.110) 2020-23: QQQ n 15 med +4.00% vs rest +1.82%
  bottom third (IS cut -0.110) 2024+: QQQ n  0 med  +nan% vs rest +1.35%

per month (last 12):
         d      m3     r3     IGV     QQQ     SPY  IGV-QQQ  IGV-SPY
2025-11-28 -0.0033 0.0288  0.0279  0.0003  0.0053   0.0276   0.0226
2025-12-31  0.0469 0.0237 -0.1530  0.0193  0.0198  -0.1723  -0.1728
2026-01-30  0.0558 0.0187 -0.0685 -0.0326 -0.0168  -0.0359  -0.0517
2026-02-27  0.0630 0.0279 -0.0484 -0.0807 -0.0787   0.0323   0.0303
2026-03-31  0.0816 0.0836  0.0482  0.1569  0.1051  -0.1087  -0.0568
2026-04-30  0.0782 0.0681  0.2835  0.1123  0.0555   0.1712   0.2280
2026-05-29  0.0598 0.0727 -0.1088 -0.0026 -0.0128  -0.1062  -0.0960
2026-06-30  0.0148 0.0182  0.0299 -0.0718 -0.0068   0.1017   0.0367
2026-07-31  0.0234 0.0345  0.1628  0.0418  0.0268   0.1210   0.1360
2026-08-31  0.0021 0.0022 -0.0318  0.0321 -0.0058  -0.0639  -0.0261
2026-09-30  0.0641 0.0387  0.0140 -0.0330  0.0088   0.0470   0.0052
2026-10-30  0.0707 0.0519 -0.0430 -0.0297 -0.0221  -0.0133  -0.0209

== 94 software postings 3m momentum bottom third -> stack 50%: stack on 91% avg exposure, 18% of days cut, 12 changes
  gated stack alone [20 bp/chg]     36.6% 2.39 -11.0% | IS  33.2% 2.41  -7.0% | OOS  41.1% 2.40  -9.3% | ex-2020  33.3% 2.27 | ex best 10 days  29.6% 2.11 | +63% +15% +42% +22% +4% +62% +67%
  main weights, gated stack [20 bp/chg]  62.8% 2.86 -12.5% | IS  68.9% 2.91  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  53.8% 2.69 | ex best 10 days  51.2% 2.59 | +143% +26% +57% +79% +36% +70% +62%
  refit mix, gated stack [20 bp/chg]  51.6% 3.00 -10.2% | IS  55.6% 3.10  -8.3% | OOS  46.6% 2.86 -10.2% | ex-2020  45.0% 2.85 | ex best 10 days  42.8% 2.74 | +108% +21% +53% +60% +24% +64% +55%
    overlays: shares 62%, buyback 16%, noise long 10%, bull call 4%, btc sleeve gated 8%, btc sleeve 16%, btc capitulation 30%
  refit mix, gated stack [2 bp/chg]  52.6% 3.00 -10.5% | IS  56.4% 3.10  -8.5% | OOS  47.8% 2.86 -10.5% | ex-2020  46.1% 2.85 | ex best 10 days  43.7% 2.74 | +108% +21% +55% +61% +25% +66% +57%
```
