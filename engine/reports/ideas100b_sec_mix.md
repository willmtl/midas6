# SEC-fundamentals leads inside the main strategy (unlevered idle-capital-to-stack mix) (2026-12-26)

Script: `engine/experiments/ideas100b/sec_mix.py` (raw output `ideas100b_sec_mix.txt`), harness `mixh.py`.
Leads: R&D jump long (12-26 #63), low net operating assets (12-26 #64), receivables-jump long leg (12-26 #60 reversed),
largest diluted-vs-basic gap quintile (12-26 #66 reversed). Each rebuilt as a daily equal-weight portfolio held over the
month after selection, then offered to the main-strategy refit as a shares-overlay stream (same as the QQQ overlay control).

Verdict: REFUTED as main-strategy additions. Every stream (and the QQQ and equal-weight-universe controls) gets 0 weight;
the main strategy stays 67.3% / 2.97 / -12.5% (IS 77.4% / 3.10, OOS 55.3% / 2.80, ex best 10 days 55.0%).

| Stream alone (2020+) | CAGR / Sharpe / DD | IS | OOS | ex best 10 days | style: beta to (QQQ - EW), alpha %/mo (t) |
|---|---|---|---|---|---|
| R&D jump | 15.6% / 0.62 / -47.8% | 10.7% / 0.47 | 22.2% / 0.91 | 3.2% | 0.52, +0.32 (1.1) |
| low net operating assets | 12.6% / 0.59 / -35.6% | 13.8% / 0.58 | 11.1% / 0.66 | 1.3% | -0.10, +0.22 (1.7) |
| receivables jump (long) | 18.2% / 0.72 / -38.4% | 17.7% / 0.67 | 18.8% / 0.79 | 5.4% | 0.15, +0.48 (2.1) |
| diluted-vs-basic gap top quintile | 15.2% / 0.67 / -36.5% | 14.2% / 0.60 | 16.5% / 0.82 | 3.9% | 0.25, +0.24 (1.8) |
| EW top-1000 universe (control) | 11.5% / 0.58 / -35.8% | 12.6% / 0.56 | 10.3% / 0.64 | 0.9% | - |

Sharpe 0.6-0.7 with 35-48% drawdowns cannot improve a 2.97-Sharpe mix; they would need to replace QQQ shares in the existing
shares overlay, and QQQ itself already gets 0 extra weight. Standalone they remain NEAR-MISS stock-picking tilts.

```
style check: monthly excess vs EW top-1000 = a + b * (QQQ - EW top-1000), 2012-01..2026-10
  R&D jump                     all      beta to QQQ-EW +0.52  alpha +0.32%/mo t +1.1  corr +0.53
  R&D jump                     IS<2024  beta to QQQ-EW +0.44  alpha +0.24%/mo t +0.7  corr +0.44
  R&D jump                     OOS      beta to QQQ-EW +0.67  alpha +0.57%/mo t +1.4  corr +0.76
  low net operating assets     all      beta to QQQ-EW -0.10  alpha +0.22%/mo t +1.7  corr -0.26
  low net operating assets     IS<2024  beta to QQQ-EW -0.15  alpha +0.26%/mo t +2.0  corr -0.41
  low net operating assets     OOS      beta to QQQ-EW -0.01  alpha +0.16%/mo t +0.5  corr -0.02
  DSO jump (long)              all      beta to QQQ-EW +0.15  alpha +0.48%/mo t +2.1  corr +0.22
  DSO jump (long)              IS<2024  beta to QQQ-EW -0.04  alpha +0.54%/mo t +2.4  corr -0.08
  DSO jump (long)              OOS      beta to QQQ-EW +0.50  alpha +0.51%/mo t +1.1  corr +0.61
  dilution gap top quintile    all      beta to QQQ-EW +0.25  alpha +0.24%/mo t +1.8  corr +0.54
  dilution gap top quintile    IS<2024  beta to QQQ-EW +0.18  alpha +0.24%/mo t +1.7  corr +0.44
  dilution gap top quintile    OOS      beta to QQQ-EW +0.38  alpha +0.30%/mo t +1.1  corr +0.70
shell shorts book: peak gross 1.66 since 2020 (sleeve scaled to 1 at that peak)
row                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year [2020, 2021, 2022, 2023, 2024, 2025, 2026]
row                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year [2020, 2021, 2022, 2023, 2024, 2025, 2026]
stack alone                         42.1% 2.56 -11.0% | IS  42.9% 2.70  -7.0% | OOS  41.1% 2.40  -9.3% | ex-2020  38.2% 2.45 | ex best 10 days  34.3% 2.29 | +73% +15% +60% +34% +4% +62% +67%
MAIN (max CAGR, IS Sharpe >= 3.1)   67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%
MAIN + QQQ shares overlay (control)  67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%
    overlays: shares 72%, buyback 22%, bull call 4%, btc sleeve gated 18%, btc sleeve 20%, btc capitulation 44%; max use 98%
    same, 5 bp per stack change     66.3% 2.94 -12.6% | IS  76.4% 3.07  -9.4% | OOS  54.3% 2.76 -12.6% | ex-2020  56.4% 2.77 | ex best 10 days  54.1% 2.68 | +157% +25% +69% +89% +35% +69% +61%
  alone: R&D jump                   15.6% 0.62 -47.8% | IS  10.7% 0.47 -47.8% | OOS  22.2% 0.91 -27.1% | ex-2020   7.0% 0.38 | ex best 10 days   3.2% 0.26 | +100% +5% -37% +25% +18% +24% +25%
MAIN + R&D jump shares overlay      67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%
    overlays: shares 72%, buyback 22%, bull call 4%, btc sleeve gated 18%, btc sleeve 20%, btc capitulation 44%; max use 98%
    same, 5 bp per stack change     66.3% 2.94 -12.6% | IS  76.4% 3.07  -9.4% | OOS  54.3% 2.76 -12.6% | ex-2020  56.4% 2.77 | ex best 10 days  54.1% 2.68 | +157% +25% +69% +89% +35% +69% +61%
  alone: low net operating assets   12.6% 0.59 -35.6% | IS  13.8% 0.58 -35.6% | OOS  11.1% 0.66 -22.9% | ex-2020   8.9% 0.51 | ex best 10 days   1.3% 0.18 | +43% +23% -17% +18% +16% +15% +3%
MAIN + low net operating assets shares overlay  67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%
    overlays: shares 72%, buyback 22%, bull call 4%, btc sleeve gated 18%, btc sleeve 20%, btc capitulation 44%; max use 98%
    same, 5 bp per stack change     66.3% 2.94 -12.6% | IS  76.4% 3.07  -9.4% | OOS  54.3% 2.76 -12.6% | ex-2020  56.4% 2.77 | ex best 10 days  54.1% 2.68 | +157% +25% +69% +89% +35% +69% +61%
  alone: DSO jump (long)            18.2% 0.72 -38.4% | IS  17.7% 0.67 -38.4% | OOS  18.8% 0.79 -25.1% | ex-2020  11.7% 0.56 | ex best 10 days   5.4% 0.33 | +76% +17% -10% +10% +13% +26% +17%
MAIN + DSO jump (long) shares overlay  67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%
    overlays: shares 72%, buyback 22%, bull call 4%, btc sleeve gated 18%, btc sleeve 20%, btc capitulation 44%; max use 98%
    same, 5 bp per stack change     66.3% 2.94 -12.6% | IS  76.4% 3.07  -9.4% | OOS  54.3% 2.76 -12.6% | ex-2020  56.4% 2.77 | ex best 10 days  54.1% 2.68 | +157% +25% +69% +89% +35% +69% +61%
  alone: dilution gap top quintile  15.2% 0.67 -36.5% | IS  14.2% 0.60 -36.5% | OOS  16.5% 0.82 -24.8% | ex-2020  10.8% 0.56 | ex best 10 days   3.9% 0.28 | +52% +22% -25% +28% +18% +19% +13%
MAIN + dilution gap top quintile shares overlay  67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%
    overlays: shares 72%, buyback 22%, bull call 4%, btc sleeve gated 18%, btc sleeve 20%, btc capitulation 44%; max use 98%
    same, 5 bp per stack change     66.3% 2.94 -12.6% | IS  76.4% 3.07  -9.4% | OOS  54.3% 2.76 -12.6% | ex-2020  56.4% 2.77 | ex best 10 days  54.1% 2.68 | +157% +25% +69% +89% +35% +69% +61%
  alone: EW top-1000 universe (control)  11.5% 0.58 -35.8% | IS  12.6% 0.56 -35.8% | OOS  10.3% 0.64 -22.6% | ex-2020   7.8% 0.48 | ex best 10 days   0.9% 0.15 | +42% +22% -19% +18% +9% +13% +9%
MAIN + EW top-1000 universe (control) shares overlay  67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%
    overlays: shares 72%, buyback 22%, bull call 4%, btc sleeve gated 18%, btc sleeve 20%, btc capitulation 44%; max use 98%
    same, 5 bp per stack change     66.3% 2.94 -12.6% | IS  76.4% 3.07  -9.4% | OOS  54.3% 2.76 -12.6% | ex-2020  56.4% 2.77 | ex best 10 days  54.1% 2.68 | +157% +25% +69% +89% +35% +69% +61%
```
