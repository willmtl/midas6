# Idea 17: jump-variation gate for the stack (2026-12-26)

**NEAR-MISS (fails the rule on CAGR).** The screen holds in both halves: when jumps make up the largest share of 10-day QQQ variance (top tercile), the stack's next-5-day median is lowest. IS +25.5 bp vs +45.7 and +67.7; OOS +6.6 bp vs +69.8 and +44.8; with a trailing-252-day rank, OOS +21.1 bp and a 56% hit rate. As a gate, Sharpe ties or edges past the main strategy, but CAGR falls a lot:
- Top tercile to 50%, refit, 20 bp per change: 53.1 / 2.98 / -10.7, OOS 45.9 / 2.82, ex best 10 days 44.1 / 2.72.
- Same gate at 2 bp per change: 61.2 / 3.02 / -11.4, OOS 52.6 / 2.91, ex best 10 days 50.7 / 2.76.
- Main strategy for comparison: 67.3 / 2.97 / -12.5, OOS 55.3 / 2.80, ex best 10 days 55.0 / 2.71.

The smaller drawdown and the higher Sharpe don't make up for 6 to 14 points of lost CAGR. Cutting the stack to 0% is worse (49.3 / 3.02 even at 2 bp). If the stack could be resized at about 2 bp instead of 20 bp, this would be worth keeping as a risk-reduction option. Revisit together with a cheaper resizing method, such as cutting only new entries.

**Method:** `engine/experiments/ideas100b/n17_jump_variation.py` (harness `mixh.py`).
- Data: 5m QQQ regular-session bars. Daily RV and bipower variation; 10-day jump share = max(RV10 - BV10, 0) / RV10, used the next day.
- Terciles: IS cut-offs, or a trailing-252-day rank.
- Gate: top tercile cuts the stack S.G to 50% or 0% (the rest goes to bills), costing 20 bp per unit change (with a 2 bp check).
- Refit: max CAGR subject to IS Sharpe >= 3.1, IS 2020-23, OOS 2024+.

```
shell shorts book: peak gross 1.66 since 2020 (sleeve scaled to 1 at that peak)
5m bars: 2488 full sessions 2017-01-03..2026-12-23; 10d jump share: median 0.06, p10 0.00, p90 0.12
row                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year [2020, 2021, 2022, 2023, 2024, 2025, 2026]
stack alone                         42.1% 2.56 -11.0% | IS  42.9% 2.70  -7.0% | OOS  41.1% 2.40  -9.3% | ex-2020  38.2% 2.45 | ex best 10 days  34.3% 2.29 | +73% +15% +60% +34% +4% +62% +67%
MAIN (max CAGR, IS Sharpe >= 3.1)   67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%
  jump share (IS cut-offs): next-5d stream P&L by tercile (IS cut-offs 0.03961 / 0.07282), bp
    IS  T1.0 n  287 med   45.7 mean   71.3 p5  -188.1 hit 66% | T2.0 n  287 med   67.7 mean   94.0 p5  -126.9 hit 75% | T3.0 n  287 med   25.5 mean   53.1 p5  -149.1 hit 60%
    OOS T1.0 n  215 med   69.8 mean   71.5 p5  -301.0 hit 69% | T2.0 n  238 med   44.8 mean   88.1 p5  -212.7 hit 65% | T3.0 n  169 med    6.6 mean   46.8 p5  -194.6 hit 52%
  jump share (IS cut-offs) vs QQQ next 5d: next-5d stream P&L by tercile (IS cut-offs 0.03961 / 0.07282), bp
    IS  T1.0 n  287 med  102.8 mean   64.1 p5  -584.1 hit 63% | T2.0 n  287 med   59.0 mean   39.1 p5  -605.8 hit 59% | T3.0 n  287 med   22.3 mean   24.0 p5  -430.4 hit 54%
    OOS T1.0 n  215 med   -7.0 mean  -30.6 p5  -531.5 hit 49% | T2.0 n  238 med   92.9 mean   81.2 p5  -427.0 hit 65% | T3.0 n  169 med   62.1 mean   66.8 p5  -380.1 hit 62%

== 17 jump share top tercile (IS cut-offs) -> stack 50%: stack on 86% avg exposure, 27% of days cut, 173 changes
  gated stack alone [20 bp/chg]     34.2% 2.39 -11.0% | IS  33.6% 2.47  -7.0% | OOS  35.0% 2.31  -9.6% | ex-2020  30.0% 2.27 | ex best 10 days  27.9% 2.11 | +68% +10% +40% +28% +2% +52% +59%
  main weights, gated stack [20 bp/chg]  61.3% 2.85 -12.3% | IS  69.4% 2.93  -9.4% | OOS  51.4% 2.76 -12.3% | ex-2020  51.3% 2.67 | ex best 10 days  49.8% 2.59 | +154% +21% +56% +83% +35% +64% +56%
  refit mix, gated stack [20 bp/chg]  53.1% 2.98 -10.7% | IS  59.0% 3.10  -8.6% | OOS  45.9% 2.82 -10.7% | ex-2020  45.2% 2.82 | ex best 10 days  44.1% 2.72 | +123% +18% +53% +67% +25% +62% +54%
    overlays: shares 60%, buyback 18%, noise long 4%, bull call 4%, btc sleeve gated 10%, btc sleeve 16%, btc capitulation 32%
  refit mix, gated stack [2 bp/chg]  61.2% 3.02 -11.4% | IS  68.1% 3.10  -9.3% | OOS  52.6% 2.91 -11.4% | ex-2020  52.3% 2.86 | ex best 10 days  50.7% 2.76 | +140% +22% +59% +80% +33% +68% +60%

== 17 jump share top tercile (IS cut-offs) -> stack 0%: stack on 73% avg exposure, 27% of days cut, 173 changes
  gated stack alone [20 bp/chg]     26.5% 2.00 -11.7% | IS  24.7% 1.96  -8.1% | OOS  28.9% 2.04 -10.1% | ex-2020  22.2% 1.83 | ex best 10 days  20.6% 1.69 | +62% +5% +22% +21% -0% +43% +51%
  main weights, gated stack [20 bp/chg]  55.3% 2.66 -12.2% | IS  61.7% 2.70 -10.3% | OOS  47.5% 2.63 -12.2% | ex-2020  45.3% 2.45 | ex best 10 days  44.3% 2.38 | +149% +17% +43% +76% +34% +59% +51%
  refit mix, gated stack [20 bp/chg]  31.4% 2.93  -6.7% | IS  34.5% 3.10  -6.3% | OOS  27.4% 2.70  -6.7% | ex-2020  26.9% 2.77 | ex best 10 days  26.2% 2.67 | +68% +11% +32% +38% +15% +37% +31%
    overlays: shares 38%, buyback 10%, noise long 34%, bull call 2%, rsi2 2%, btc sleeve gated 4%, btc sleeve 12%, btc capitulation 14%
  refit mix, gated stack [2 bp/chg]  49.3% 3.02  -9.1% | IS  53.0% 3.10  -7.7% | OOS  44.7% 2.91  -9.1% | ex-2020  42.4% 2.85 | ex best 10 days  41.5% 2.77 | +109% +19% +44% +61% +27% +56% +53%
  jump share (trailing-252d rank): next-5d stream P&L by tercile (IS cut-offs 0.3333 / 0.6667), bp
    IS  T1.0 n  241 med   33.6 mean   52.2 p5  -202.8 hit 64% | T2.0 n  229 med   57.4 mean   75.6 p5  -103.4 hit 72% | T3.0 n  266 med   24.1 mean   39.2 p5  -144.9 hit 60%
    OOS T1.0 n  204 med   71.2 mean   65.0 p5  -312.4 hit 70% | T2.0 n  226 med   33.2 mean   78.1 p5  -199.3 hit 62% | T3.0 n  192 med   21.1 mean   69.4 p5  -194.3 hit 56%
  jump share (trailing-252d rank) vs QQQ next 5d: next-5d stream P&L by tercile (IS cut-offs 0.3333 / 0.6667), bp
    IS  T1.0 n  241 med   82.1 mean   27.4 p5  -665.9 hit 59% | T2.0 n  229 med   59.0 mean   46.2 p5  -468.0 hit 59% | T3.0 n  266 med   20.8 mean   12.5 p5  -432.7 hit 53%
    OOS T1.0 n  204 med   16.5 mean  -20.8 p5  -522.2 hit 52% | T2.0 n  226 med   70.7 mean   60.3 p5  -422.5 hit 61% | T3.0 n  192 med   69.1 mean   76.2 p5  -408.0 hit 63%

== 17 jump share top tercile (trailing-252d rank) -> stack 50%: stack on 86% avg exposure, 27% of days cut, 173 changes
  gated stack alone [20 bp/chg]     33.8% 2.35 -11.0% | IS  34.9% 2.47  -7.0% | OOS  32.4% 2.19  -9.7% | ex-2020  29.0% 2.20 | ex best 10 days  27.5% 2.06 | +73% +12% +42% +26% +2% +49% +53%
  main weights, gated stack [20 bp/chg]  60.8% 2.83 -12.3% | IS  70.5% 2.94  -9.4% | OOS  49.1% 2.68 -12.3% | ex-2020  50.4% 2.63 | ex best 10 days  49.3% 2.56 | +159% +22% +57% +82% +35% +62% +52%
  refit mix, gated stack [20 bp/chg]  53.6% 2.94 -10.8% | IS  61.0% 3.10  -8.6% | OOS  44.5% 2.73 -10.8% | ex-2020  45.0% 2.77 | ex best 10 days  44.5% 2.69 | +132% +19% +55% +66% +24% +61% +51%
    overlays: shares 64%, buyback 18%, noise long 2%, bull call 4%, btc sleeve gated 10%, btc sleeve 16%, btc capitulation 32%
  refit mix, gated stack [2 bp/chg]  60.5% 3.00 -11.3% | IS  68.4% 3.10  -9.4% | OOS  50.9% 2.88 -11.3% | ex-2020  51.6% 2.85 | ex best 10 days  50.1% 2.75 | +140% +23% +59% +80% +32% +68% +56%

== 17 jump share top tercile (trailing-252d rank) -> stack 0%: stack on 73% avg exposure, 27% of days cut, 173 changes
  gated stack alone [20 bp/chg]     25.8% 1.92 -12.0% | IS  27.3% 2.05  -7.6% | OOS  24.0% 1.77 -10.2% | ex-2020  20.3% 1.68 | ex best 10 days  19.9% 1.61 | +73% +8% +25% +18% -0% +37% +40%
  main weights, gated stack [20 bp/chg]  54.4% 2.61 -12.2% | IS  63.9% 2.74  -9.6% | OOS  43.0% 2.46 -12.2% | ex-2020  43.6% 2.37 | ex best 10 days  43.5% 2.33 | +159% +19% +45% +73% +34% +55% +42%
  refit mix, gated stack [20 bp/chg]  32.4% 2.85  -7.0% | IS  37.5% 3.10  -5.9% | OOS  26.1% 2.51  -7.0% | ex-2020  27.1% 2.65 | ex best 10 days  27.0% 2.59 | +77% +12% +35% +39% +15% +36% +28%
    overlays: shares 42%, buyback 10%, noise long 32%, bull call 2%, btc sleeve gated 6%, btc sleeve 10%, btc capitulation 18%
  refit mix, gated stack [2 bp/chg]  48.1% 2.95  -9.2% | IS  54.2% 3.10  -7.0% | OOS  40.6% 2.75  -9.2% | ex-2020  40.3% 2.75 | ex best 10 days  40.4% 2.70 | +117% +22% +44% +57% +27% +52% +44%
```
