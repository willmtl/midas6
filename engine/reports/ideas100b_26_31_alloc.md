# Ideas 26-31: allocation, sizing and cash inside the main strategy (2026-12-26)

Main strategy for comparison: 67.3 / 2.97 / -12.5; IS 77.4 / 3.10; OOS 55.3 / 2.80; ex best 10 days 55.0 / 2.71.
Main strategy down weeks: p5 -2.73%, p1 -4.50%, worst -7.52%.

**26 Exponentiated-gradient online weights: REFUTED.**
- With the eta picked on IS (0.5): 46.5 / 2.28 / -13.5, OOS 39.2 / 2.37, ex best 10 days 32.0 / 1.93.
- Uniform static: 41.8 / 2.33.
- Higher eta piles into the BTC sleeve. At eta 20: IS CAGR 70.7%, IS Sharpe 1.14.
- Weekly tails are worse (worst week -9.75%).
- The online learner never finds the stack-heavy, constrained mix that the IS fit does.

**27 James-Stein shrinkage of the main weights toward equal weights: REFUTED.**
- The jackknife (leave one IS year out) gives lambda 0.56.
  - Weights move a lot between refits: shares 38-80%.
  - Shrinking still hurts monotonically, OOS included.
- Results:
  - Lambda 0.1: 64.7 / 2.96, OOS 52.5 / 2.78.
  - Lambda 0.25: 60.7 / 2.90.
  - Lambda 0.56: 52.5 / 2.66, OOS 40.5 / 2.61.
- Equal weights add the weak overlays (RSI(2), CEF), and those dilute.

**28 Maximum diversification (Choueifaty): REFUTED.**
- The weights are 8% stack and 34% RSI(2) (diversification ratio 2.59).
- Results:
  - Scaled to IS max use 1: 20.7 / 3.07 / -4.2, OOS 18.3 / 2.83.
  - As is (idle cash in bills): 12.3 / 3.00.
- Sharpe is fine but CAGR collapses. A refit started from the max-diversification weights goes straight back to the main weights.

**29 Max CAGR subject to IS daily CVaR no worse than the stack alone: NEAR-MISS (the same CAGR/Sharpe trade-off as a lower Sharpe floor).**
- 5% CVaR version:
  - 55.6 / 3.06 / -10.8, OOS 49.2 / 2.86, ex best 10 days 46.6 / 2.81.
  - Down weeks p5 -2.39%, worst -6.55%.
- 1% CVaR version:
  - 57.9 / 3.06 / -11.4, OOS 51.3 / 2.83, ex best 10 days 49.0 / 2.81.
- Sharpe and the tails are better on every line (IS, OOS, ex best 10 days), but CAGR is 9-12 points lower.
- This is a sensible "defensive" setting of the main strategy. It moves along the frontier and does not shift it.

**30 Quarterly profit ratchet: REFUTED.**
- Once quarter-to-date stack return reaches X, 50% of the stack goes to bills:
  - X = 5%: refit 51.6 / 2.91.
  - X = 10%: 58.9 / 2.94.
  - X = 15%: 61.5 / 2.95, OOS 50.6 / 2.75.
- Moving the slice into QQQ shares instead is worse on Sharpe (main weights, X = 10%: 61.3 / 2.71).
- Strong quarters keep running for the stack.

**31 Correlation throttle (overlay x 0.5 when its 60-day correlation to the stack > 0.6): REFUTED (no effect).**
- The overlays that carry the main weights (shares, buyback, BTC legs) are almost never above 0.6. Only bull call, RSI(2) and CEF get throttled.
- Results:
  - Main weights: 67.1 / 2.97, OOS 54.7 / 2.79.
  - Threshold 0.4, refit: 65.7 / 2.98, OOS 54.7 / 2.81.
- Down-week tails are unchanged (worst week -7.52%).

**Method:** `engine/experiments/ideas100b/n26_31_alloc.py` (harness `mixh.py`).
- Setup: the mix_sweep book (overlays take weight x activity, the stack holds the rest, use <= 1). Weights are fitted on IS 2020-23; OOS 2024+.
- Idea 26: experts are the stack and each overlay with its idle capital in the stack. Walk-forward multiplicative updates; eta picked on IS.
- Idea 27: jackknife over IS years.
- Idea 28: long-only minimum variance on the IS correlation matrix of the streams, divided by their volatility.
- Idea 29: CVaR constraint on IS daily excess returns.
- Idea 30: gate on quarter-to-date stack return, 20 bp per change.
- Idea 31: throttle using the lagged 60-day correlation.

```
shell shorts book: peak gross 1.66 since 2020 (sleeve scaled to 1 at that peak)
row                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year [2020, 2021, 2022, 2023, 2024, 2025, 2026]
stack alone                         42.1% 2.56 -11.0% | IS  42.9% 2.70  -7.0% | OOS  41.1% 2.40  -9.3% | ex-2020  38.2% 2.45 | ex best 10 days  34.3% 2.29 | +73% +15% +60% +34% +4% +62% +67%
MAIN (max CAGR, IS Sharpe >= 3.1)   67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%
    down weeks MAIN: full p5 -2.73% p1 -4.50% worst -7.52% weeks<-3% 15 | IS p5 -2.78% p1 -3.73% worst -4.88% weeks<-3% 8 | OOS p5 -2.23% p1 -5.44% worst -7.52% weeks<-3% 7

=== 26: exponentiated-gradient online weights ===
  eta    0: IS CAGR  49.4% Sharpe 2.34 | final weights shares 10%, buyback 10%, noise long 10%, bull call 10%, rsi2 10%, cef cheap 10%, btc sleeve gated 10%, btc sleeve 10%, btc capitulation 10%
  eta  0.5: IS CAGR  52.4% Sharpe 2.26 | final weights shares 10%, buyback 12%, noise long 4%, bull call 13%, rsi2 3%, cef cheap 3%, btc sleeve gated 18%, btc sleeve 18%, btc capitulation 11%
  eta    1: IS CAGR  53.5% Sharpe 2.01 | final weights shares 8%, buyback 12%, bull call 13%, btc sleeve gated 24%, btc sleeve 26%, btc capitulation 9%
  eta    2: IS CAGR  52.0% Sharpe 1.51 | final weights shares 4%, buyback 9%, bull call 8%, btc sleeve gated 33%, btc sleeve 39%, btc capitulation 5%
  eta    5: IS CAGR  56.5% Sharpe 1.18 | final weights buyback 3%, btc sleeve gated 38%, btc sleeve 58%
  eta   10: IS CAGR  67.2% Sharpe 1.16 | final weights btc sleeve gated 30%, btc sleeve 69%
  eta   20: IS CAGR  70.7% Sharpe 1.14 | final weights btc sleeve gated 16%, btc sleeve 84%
  eta   50: IS CAGR  61.0% Sharpe 1.04 | final weights btc sleeve 98%
  eta picked on IS Sharpe: 0.5
EG eta 0.5 (walk-forward from uniform)  46.5% 2.28 -13.5% | IS  52.4% 2.26 -13.5% | OOS  39.2% 2.37 -10.5% | ex-2020  39.7% 2.40 | ex best 10 days  32.0% 1.93 | +105% +23% +53% +47% +23% +52% +45%
EG eta 0 (uniform, static)          41.8% 2.33 -14.2% | IS  49.4% 2.34 -14.2% | OOS  32.5% 2.45  -8.2% | ex-2020  34.1% 2.58 | ex best 10 days  28.3% 2.05 | +110% +20% +48% +41% +17% +46% +36%
    down weeks EG eta 0.5: full p5 -2.34% p1 -4.95% worst -9.75% weeks<-3% 13 | IS p5 -2.28% p1 -4.80% worst -9.75% weeks<-3% 6 | OOS p5 -2.35% p1 -4.68% worst -6.44% weeks<-3% 7

=== 27: shrink the main weights toward equal weights ===
  refit without IS year 2020: shares 80%, buyback 18%, noise long 16%, bull call 10%, btc sleeve gated 6%, btc sleeve 14%, btc capitulation 18%
  refit without IS year 2021: shares 38%, buyback 14%, bull call 8%, btc sleeve gated 50%, btc sleeve 18%, btc capitulation 12%
  refit without IS year 2022: shares 74%, bull call 4%, btc sleeve gated 18%, btc sleeve 24%, btc capitulation 44%
  refit without IS year 2023: shares 74%, bull call 4%, btc sleeve gated 34%, btc sleeve 8%
  jackknife weight variance 0.290, distance to equal 0.517 -> lambda 0.56; equal weight each 13%
  shrink lambda 0.00                67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%
  shrink lambda 0.10                64.7% 2.96 -12.1% | IS  74.7% 3.09 -10.2% | OOS  52.5% 2.78 -12.1% | ex-2020  54.8% 2.80 | ex best 10 days  52.7% 2.69 | +156% +25% +67% +85% +35% +67% +58%
  shrink lambda 0.25                60.7% 2.90 -11.5% | IS  70.8% 3.03 -11.5% | OOS  48.5% 2.74 -11.5% | ex-2020  50.9% 2.77 | ex best 10 days  48.7% 2.63 | +151% +25% +63% +77% +32% +62% +53%
  shrink lambda 0.50                54.1% 2.72 -13.6% | IS  64.2% 2.81 -13.6% | OOS  42.0% 2.64 -10.5% | ex-2020  44.6% 2.70 | ex best 10 days  41.2% 2.44 | +142% +23% +57% +65% +29% +55% +44%
  shrink lambda 0.56 (jackknife)    52.5% 2.66 -14.1% | IS  62.6% 2.73 -14.1% | OOS  40.5% 2.61 -10.3% | ex-2020  43.1% 2.67 | ex best 10 days  39.3% 2.38 | +139% +23% +55% +62% +28% +53% +41%
  shrink lambda 1.00                41.3% 2.06 -18.1% | IS  51.0% 2.08 -18.1% | OOS  29.7% 2.24  -8.8% | ex-2020  32.6% 2.36 | ex best 10 days  25.6% 1.73 | +121% +21% +44% +43% +22% +41% +27%

=== 28: maximum diversification ===
  MD weights (div ratio 2.59): stack 8%, shares 21%, buyback 6%, noise long 15%, bull call 1%, rsi2 34%, btc sleeve gated 5%, btc capitulation 9%
  MD overlays scaled to IS max use 1, idle -> stack  20.7% 3.07  -4.2% | IS  22.6% 3.25  -4.2% | OOS  18.3% 2.83  -4.0% | ex-2020  19.1% 3.02 | ex best 10 days  17.4% 2.84 | +33% +11% +25% +25% +10% +25% +20%
  MD weights as is (idle -> bills)  12.3% 3.00  -2.8% | IS  13.9% 3.12  -2.8% | OOS  10.3% 2.83  -2.2% | ex-2020  11.3% 2.99 | ex best 10 days  10.0% 2.75 | +20% +7% +15% +16% +8% +14% +9%
  refit from MD start               67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%

=== 29: max CAGR s.t. IS daily CVaR no worse than the stack alone ===
  5% CVaR: stack alone -1.88%, main -2.36%, this mix -1.88%
  max CAGR s.t. 5% CVaR >= stack    55.6% 3.06 -10.8% | IS  60.8% 3.22  -9.2% | OOS  49.2% 2.86 -10.8% | ex-2020  50.0% 2.96 | ex best 10 days  46.6% 2.81 | +102% +18% +69% +72% +23% +72% +58%
    overlays: shares 50%, buyback 24%, noise long 2%, bull call 4%, rsi2 4%, btc sleeve gated 12%, btc sleeve 6%, btc capitulation 34%
    down weeks 5% CVaR mix: full p5 -2.39% p1 -3.96% worst -6.55% weeks<-3% 11 | IS p5 -2.38% p1 -3.31% worst -3.78% weeks<-3% 5 | OOS p5 -2.08% p1 -5.18% worst -6.55% weeks<-3% 6
  1% CVaR: stack alone -2.97%, main -3.66%, this mix -2.97%
  max CAGR s.t. 1% CVaR >= stack    57.9% 3.06 -11.4% | IS  63.3% 3.23  -7.9% | OOS  51.3% 2.83 -11.4% | ex-2020  52.2% 2.92 | ex best 10 days  49.0% 2.81 | +105% +19% +71% +76% +27% +71% +61%
    overlays: shares 42%, buyback 26%, noise long 2%, bull call 2%, rsi2 2%, btc sleeve gated 16%, btc sleeve 8%, btc capitulation 34%
    down weeks 1% CVaR mix: full p5 -2.40% p1 -4.09% worst -6.78% weeks<-3% 12 | IS p5 -2.40% p1 -3.47% worst -4.01% weeks<-3% 5 | OOS p5 -2.13% p1 -5.42% worst -6.78% weeks<-3% 7

=== 30: quarterly profit ratchet ===

== 30 QTD stack >= 5% -> 50% of stack to bills until quarter end: stack on 80% avg exposure, 40% of days cut, 39 changes
  gated stack alone [20 bp/chg]     29.4% 2.32  -9.3% | IS  30.6% 2.58  -7.0% | OOS  27.9% 2.06  -9.3% | ex-2020  27.0% 2.21 | ex best 10 days  23.3% 2.03 | +47% +14% +37% +28% +5% +42% +41%
  main weights, gated stack [20 bp/chg]  56.8% 2.79 -12.5% | IS  67.1% 2.95  -9.4% | OOS  44.5% 2.58 -12.5% | ex-2020  48.5% 2.63 | ex best 10 days  45.7% 2.52 | +130% +25% +53% +87% +36% +56% +42%
  refit mix, gated stack [20 bp/chg]  51.6% 2.91 -11.3% | IS  59.4% 3.10  -9.1% | OOS  42.0% 2.65 -11.3% | ex-2020  45.2% 2.78 | ex best 10 days  42.2% 2.65 | +106% +21% +53% +76% +27% +58% +42%
    overlays: shares 72%, buyback 20%, bull call 4%, btc sleeve gated 10%, btc sleeve 16%, btc capitulation 38%
  refit mix, gated stack [2 bp/chg]  53.5% 2.91 -11.6% | IS  62.2% 3.10  -9.1% | OOS  43.0% 2.66 -11.6% | ex-2020  46.4% 2.76 | ex best 10 days  43.8% 2.65 | +115% +23% +53% +79% +30% +57% +43%

== 30 QTD stack >= 10% -> 50% of stack to bills until quarter end: stack on 90% avg exposure, 21% of days cut, 24 changes
  gated stack alone [20 bp/chg]     35.5% 2.46  -9.3% | IS  36.8% 2.67  -7.0% | OOS  33.7% 2.22  -9.3% | ex-2020  32.8% 2.36 | ex best 10 days  28.2% 2.17 | +55% +15% +51% +32% +4% +55% +49%
  main weights, gated stack [20 bp/chg]  61.4% 2.88 -12.5% | IS  71.6% 3.03  -9.4% | OOS  49.1% 2.68 -12.5% | ex-2020  52.9% 2.73 | ex best 10 days  49.4% 2.61 | +137% +26% +62% +89% +36% +65% +48%
  refit mix, gated stack [20 bp/chg]  58.9% 2.94 -12.1% | IS  67.9% 3.10  -9.3% | OOS  48.0% 2.72 -12.1% | ex-2020  51.5% 2.80 | ex best 10 days  48.0% 2.68 | +123% +24% +62% +86% +32% +66% +48%
    overlays: shares 68%, buyback 22%, bull call 4%, btc sleeve gated 12%, btc sleeve 20%, btc capitulation 42%
  refit mix, gated stack [2 bp/chg]  59.9% 2.94 -12.2% | IS  69.2% 3.10  -9.4% | OOS  48.7% 2.73 -12.2% | ex-2020  52.1% 2.80 | ex best 10 days  48.7% 2.68 | +128% +24% +63% +86% +33% +66% +49%

== 30 QTD stack >= 15% -> 50% of stack to bills until quarter end: stack on 95% avg exposure, 11% of days cut, 14 changes
  gated stack alone [20 bp/chg]     38.1% 2.49  -9.3% | IS  39.2% 2.65  -7.0% | OOS  36.8% 2.30  -9.3% | ex-2020  34.9% 2.38 | ex best 10 days  30.5% 2.20 | +63% +15% +51% +35% +4% +58% +56%
  main weights, gated stack [20 bp/chg]  63.6% 2.90 -12.5% | IS  73.5% 3.03  -9.4% | OOS  51.6% 2.73 -12.5% | ex-2020  54.5% 2.74 | ex best 10 days  51.5% 2.64 | +145% +26% +62% +92% +36% +66% +55%
  refit mix, gated stack [20 bp/chg]  61.5% 2.95 -12.2% | IS  70.5% 3.10  -9.4% | OOS  50.6% 2.75 -12.2% | ex-2020  53.1% 2.80 | ex best 10 days  50.3% 2.69 | +136% +24% +63% +86% +32% +67% +55%
    overlays: shares 70%, buyback 22%, bull call 4%, btc sleeve gated 16%, btc sleeve 18%, btc capitulation 38%
  refit mix, gated stack [2 bp/chg]  61.9% 2.96 -12.2% | IS  71.0% 3.10  -9.4% | OOS  51.0% 2.77 -12.2% | ex-2020  53.5% 2.80 | ex best 10 days  50.7% 2.70 | +136% +24% +63% +87% +33% +68% +55%

== 30 QTD stack >= 5% -> 50% of stack to QQQ shares until quarter end: stack on 80% avg exposure, 40% of days cut, 39 changes
  gated stack alone [20 bp/chg]     32.0% 1.91  -9.5% | IS  33.2% 1.98  -9.1% | OOS  30.5% 1.82  -9.5% | ex-2020  27.9% 1.78 | ex best 10 days  24.5% 1.61 | +66% +13% +23% +42% +4% +45% +47%
  main weights, gated stack [20 bp/chg]  56.8% 2.50 -12.1% | IS  65.7% 2.61 -10.4% | OOS  46.0% 2.36 -12.1% | ex-2020  46.8% 2.29 | ex best 10 days  45.1% 2.21 | +150% +23% +34% +96% +36% +56% +47%

== 30 QTD stack >= 10% -> 50% of stack to QQQ shares until quarter end: stack on 90% avg exposure, 21% of days cut, 24 changes
  gated stack alone [20 bp/chg]     36.4% 2.20  -9.4% | IS  35.2% 2.18  -8.9% | OOS  37.9% 2.23  -9.3% | ex-2020  32.4% 2.10 | ex best 10 days  28.8% 1.91 | +68% +15% +30% +37% +4% +60% +58%
  main weights, gated stack [20 bp/chg]  61.3% 2.71 -12.5% | IS  68.3% 2.74 -10.4% | OOS  52.8% 2.68 -12.5% | ex-2020  51.5% 2.53 | ex best 10 days  49.4% 2.43 | +152% +26% +40% +93% +36% +70% +55%

== 30 QTD stack >= 15% -> 50% of stack to QQQ shares until quarter end: stack on 95% avg exposure, 11% of days cut, 14 changes
  gated stack alone [20 bp/chg]     38.2% 2.32  -9.4% | IS  36.7% 2.32  -8.9% | OOS  40.1% 2.33  -9.3% | ex-2020  34.5% 2.24 | ex best 10 days  30.5% 2.04 | +67% +15% +37% +36% +4% +61% +64%
  main weights, gated stack [20 bp/chg]  63.4% 2.80 -12.5% | IS  70.5% 2.84 -10.4% | OOS  54.7% 2.76 -12.5% | ex-2020  53.8% 2.64 | ex best 10 days  51.3% 2.53 | +151% +26% +48% +92% +36% +70% +60%

=== 31: correlation throttle ===
  threshold 0.6: days throttled: shares 0%, buyback 0%, noise long 0%, bull call 11%, rsi2 9%, cef cheap 20%, btc sleeve gated 0%, btc sleeve 0%, btc capitulation 0%
  throttle > 0.6, main weights      67.1% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  54.7% 2.79 -12.5% | ex-2020  57.1% 2.80 | ex best 10 days  54.9% 2.71 | +159% +26% +70% +91% +36% +68% +62%
    down weeks throttle 0.6 main w: full p5 -2.73% p1 -4.50% worst -7.52% weeks<-3% 15 | IS p5 -2.78% p1 -3.73% worst -4.88% weeks<-3% 8 | OOS p5 -2.23% p1 -5.44% worst -7.52% weeks<-3% 7
  throttle > 0.6, refit             67.0% 2.96 -12.2% | IS  77.8% 3.10  -8.8% | OOS  54.1% 2.78 -12.2% | ex-2020  56.2% 2.78 | ex best 10 days  54.6% 2.70 | +169% +27% +68% +86% +36% +66% +62%
    down weeks throttle 0.6 refit: full p5 -2.75% p1 -4.63% worst -7.58% weeks<-3% 14 | IS p5 -2.76% p1 -3.73% worst -5.10% weeks<-3% 7 | OOS p5 -2.29% p1 -5.37% worst -7.58% weeks<-3% 7
  threshold 0.4: days throttled: shares 0%, buyback 0%, noise long 8%, bull call 23%, rsi2 25%, cef cheap 43%, btc sleeve gated 0%, btc sleeve 0%, btc capitulation 3%
  throttle > 0.4, main weights      66.4% 2.96 -12.5% | IS  75.8% 3.08  -9.4% | OOS  54.9% 2.80 -12.5% | ex-2020  56.7% 2.80 | ex best 10 days  54.2% 2.70 | +154% +26% +67% +90% +36% +69% +62%
    down weeks throttle 0.4 main w: full p5 -2.64% p1 -4.50% worst -7.52% weeks<-3% 15 | IS p5 -2.62% p1 -3.73% worst -4.88% weeks<-3% 8 | OOS p5 -2.23% p1 -5.44% worst -7.52% weeks<-3% 7
  throttle > 0.4, refit             65.7% 2.98 -12.4% | IS  74.8% 3.10  -9.4% | OOS  54.7% 2.81 -12.4% | ex-2020  56.4% 2.82 | ex best 10 days  53.9% 2.72 | +150% +25% +67% +90% +35% +70% +62%
    down weeks throttle 0.4 refit: full p5 -2.64% p1 -4.42% worst -7.46% weeks<-3% 15 | IS p5 -2.62% p1 -3.71% worst -4.69% weeks<-3% 8 | OOS p5 -2.23% p1 -5.44% worst -7.46% weeks<-3% 7
```
