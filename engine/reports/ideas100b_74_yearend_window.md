# Idea 74: year-end bank balance-sheet window

**Verdict: REFUTED.** The last 10 sessions of December (bank balance-sheet and G-SIB year-end) carry no risk for QQQ or the stack that a gate can use.

Stack stream over the last 10 December sessions, per year 2020-25: +0.73%, +2.19%, +2.53%, -1.21%, +1.10%, -0.51%.
- IS median +1.46% vs +1.26% for the same window in other months.
- 2024-25 median +0.30%.

QQQ over the same window, per year 2016-25: -1.72%, -0.08%, -4.23%, +1.60%, +1.54%, +2.85%, -3.83%, +1.52%, -5.01%, +0.42%. That is 5 of 10 up, with no stable sign.

SOFR year-end spikes (max in December minus Dec 1):
- Only 2018 (+77 bp) and 2022 (+50 bp). Every other year was 0-2 bp; the December median is 1 bp vs 2 bp in other months.
- QQQ fell in both spike years, but the stack still made +2.53% in December 2022.

Gates (main strategy 67.3 CAGR / 2.97 Sharpe / -12.5 DD):

| Stack gate in the last 10 December sessions | Refit CAGR / Sharpe | OOS CAGR / Sharpe | Ex top 10 days |
|---|---|---|---|
| 50% | 66.8 / 2.98 | 55.4 / 2.83 | 54.7 |
| 0% | 65.6 / 3.00 | 55.3 / 2.87 | 53.8 |

The 0% gate's +0.03 Sharpe comes from cutting stack exposure while CAGR falls. That is not evidence.

Variants: 2 gate levels.

## Output

```
shell shorts book: peak gross 1.66 since 2020 (sleeve scaled to 1 at that peak)
row                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year [2020, 2021, 2022, 2023, 2024, 2025, 2026]
stack alone                         42.1% 2.56 -11.0% | IS  42.9% 2.70  -7.0% | OOS  41.1% 2.40  -9.3% | ex-2020  38.2% 2.45 | ex best 10 days  34.3% 2.29 | +73% +15% +60% +34% +4% +62% +67%
MAIN (max CAGR, IS Sharpe >= 3.1)   67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%
last 10 sessions of December, per year (QQQ, stack stream, SOFR max in window minus SOFR on Dec 1):
  2016: QQQ -1.72%  SOFR    n/a
  2017: QQQ -0.08%  SOFR    n/a
  2018: QQQ -4.23%  SOFR   +77 bp
  2019: QQQ +1.60%  SOFR    +0 bp
  2020: QQQ +1.54%  stack +0.73%  SOFR    +2 bp
  2021: QQQ +2.85%  stack +2.19%  SOFR    +0 bp
  2022: QQQ -3.83%  stack +2.53%  SOFR   +50 bp
  2023: QQQ +1.52%  stack -1.21%  SOFR    +1 bp
  2024: QQQ -5.01%  stack +1.10%  SOFR    +1 bp
  2025: QQQ +0.42%  stack -0.51%  SOFR    +0 bp

  2005-2019:
    QQQ   Dec: n   4 med  -0.90% p10  -3.48% p90  +1.09% mean  -1.11% hit 25% | n  33 med  +1.07% p10  -2.83% p90  +3.55% mean  +0.57% hit 70%
    QQQ   Mar/Jun/Sep: n   9 med  -0.37% p10  -3.74% p90  +1.23% mean  -0.83% hit 44%

  2020-2023:
    QQQ   Dec: n   4 med  +1.53% p10  -2.23% p90  +2.45% mean  +0.52% hit 75% | n  44 med  +1.21% p10  -6.47% p90  +5.24% mean  +0.34% hit 59%
    QQQ   Mar/Jun/Sep: n  12 med  +0.47% p10  -5.18% p90  +5.04% mean  +0.30% hit 50%
    stack Dec: n   4 med  +1.46% p10  -0.63% p90  +2.42% mean  +1.06% hit 75% | n  42 med  +1.26% p10  -0.89% p90  +4.08% mean  +1.45% hit 64%

  2024-2025:
    QQQ   Dec: n   2 med  -2.29% p10  -4.46% p90  -0.12% mean  -2.29% hit 50% | n  22 med  +0.54% p10  -2.15% p90  +3.75% mean  +0.57% hit 64%
    QQQ   Mar/Jun/Sep: n   6 med  +1.33% p10  -1.18% p90  +3.91% mean  +1.35% hit 83%
    stack Dec: n   2 med  +0.30% p10  -0.35% p90  +0.94% mean  +0.30% hit 50% | n  22 med  +0.47% p10  -0.76% p90  +3.59% mean  +1.16% hit 64%

SOFR max-minus-first-day within the month (bp), Dec vs others: Dec median 1, others median 2, Dec values [77, 0, 2, 0, 50, 1, 1, 0, 18]

== 74 stack 50% in the last 10 sessions of December: stack on 98% avg exposure, 4% of days cut, 13 changes
  gated stack alone [20 bp/chg]     41.7% 2.57  -9.3% | IS  41.9% 2.69  -7.1% | OOS  41.3% 2.43  -9.3% | ex-2020  37.8% 2.47 | ex best 10 days  33.8% 2.29 | +73% +14% +58% +35% +4% +62% +69%
  main weights, gated stack [20 bp/chg]  67.2% 2.98 -12.5% | IS  76.6% 3.08  -9.4% | OOS  55.7% 2.83 -12.5% | ex-2020  57.2% 2.82 | ex best 10 days  54.8% 2.72 | +158% +25% +68% +91% +36% +70% +64%
  refit mix, gated stack [20 bp/chg]  66.8% 2.98 -12.5% | IS  76.2% 3.10  -9.3% | OOS  55.4% 2.83 -12.5% | ex-2020  56.9% 2.82 | ex best 10 days  54.7% 2.72 | +157% +24% +68% +91% +35% +70% +64%
    overlays: shares 68%, buyback 22%, bull call 4%, btc sleeve gated 16%, btc sleeve 22%, btc capitulation 42%
  refit mix, gated stack [2 bp/chg]  67.2% 2.99 -12.5% | IS  76.6% 3.10  -9.4% | OOS  55.8% 2.84 -12.5% | ex-2020  57.3% 2.83 | ex best 10 days  54.9% 2.73 | +158% +25% +69% +90% +35% +70% +64%

== 74 stack 0% in the last 10 sessions of December: stack on 96% avg exposure, 4% of days cut, 13 changes
  gated stack alone [20 bp/chg]     41.2% 2.55  -9.4% | IS  40.9% 2.65  -8.3% | OOS  41.6% 2.44  -9.4% | ex-2020  37.3% 2.45 | ex best 10 days  33.4% 2.28 | +72% +13% +55% +35% +3% +62% +71%
  main weights, gated stack [20 bp/chg]  66.9% 2.97 -12.5% | IS  75.8% 3.06  -9.4% | OOS  56.2% 2.86 -12.5% | ex-2020  57.1% 2.81 | ex best 10 days  54.6% 2.71 | +157% +24% +66% +92% +35% +70% +66%
  refit mix, gated stack [20 bp/chg]  65.6% 3.00 -12.1% | IS  74.1% 3.10  -9.0% | OOS  55.3% 2.87 -12.1% | ex-2020  55.9% 2.84 | ex best 10 days  53.8% 2.74 | +154% +23% +65% +89% +33% +70% +66%
    overlays: shares 70%, buyback 20%, bull call 4%, btc sleeve gated 16%, btc sleeve 20%, btc capitulation 42%
  refit mix, gated stack [2 bp/chg]  66.6% 3.01 -12.4% | IS  75.0% 3.10  -9.4% | OOS  56.3% 2.89 -12.4% | ex-2020  57.1% 2.86 | ex best 10 days  54.6% 2.75 | +153% +23% +67% +91% +34% +72% +67%
```
