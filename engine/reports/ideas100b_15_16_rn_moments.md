# New ideas 15 and 16: risk-neutral skewness/kurtosis gate, Martin SVIX bound (2026-12-26)

**Verdict: 15 REFUTED, 16 REFUTED.**
- **15 Bakshi-Kapadia-Madan skewness / kurtosis gate.** The IS ordering flips OOS. On IS cut-offs, the most negative skew
  tercile is the stack's worst week in IS (median +25 bp vs +82 bp) but its best OOS (+53 bp). Implied skew drifted more
  negative after 2023, so 60% of OOS weeks land in that tercile. Trailing-252-day ranks fix the drift but not the sign.
  Best version (kurtosis rank, middle tercile -> stack 50%, mix refit): 61.0 / 2.93 / -13.3, OOS 46.7 / 2.70, vs main
  67.3 / 2.97 / -12.5, OOS 55.3 / 2.80. Every version loses CAGR and Sharpe, full, OOS and ex best 10 days, even at
  2 bp per resize.
- **16 SVIX lower bound -> QQQ shares.** As an overlay, the refit gives QQQ shares 0% under both triggers and even with
  no trigger: the main strategy already uses up to 98% of equity. As written (the stack's slice moves to QQQ shares while
  the bound is high), it is much worse. Top IS tercile, 50% of the stack: 23.0 / 2.83 / -5.2 after refit, and 63.0 / 2.64 /
  -16.8 with the main weights. Shares in high-implied-vol weeks add 2022-style drawdown the stack's puts avoid. The bound's
  top tercile does carry higher QQQ 20-day returns (IS median +433 vs +223 bp, OOS +533 bp), but OOS n = 47 days.

Method: `engine/experiments/ideas100b/n15_16_rn_moments.py` with harness `mixh.py` (exec of mix_sweep.py, unlevered).
Each day, the 15:50 QQQ expiry with DTE nearest 30 (20-45) from chain_1550. Forward from put-call parity. OTM mids with
bid > 0, trapezoid integrals; BKM moments; SVIX lower bound = 2/F^2 x the integral of OTM prices, annualised. Signals are
used the next day. For 15, the signal is weekly: the week's last value sets the next week. The worst tercile is picked by
IS median next-5-day stack P&L. The stack gate puts the cut slice in bills (or QQQ shares for 16) at 20 bp per unit
change, with a 2 bp check. The mix is refit (max CAGR, IS Sharpe >= 3.1) from the main weights; OOS 2024+.

```
shell shorts book: peak gross 1.66 since 2020 (sleeve scaled to 1 at that peak)
moments: 1725 days 2020-01-02..2026-12-23, strikes median 104
            skew        kurt    svix_lb        vol          n
count  1725.0000   1725.0000  1725.0000  1725.0000  1725.0000
mean     -3.7488     46.2554     0.0644     0.2592   116.7397
std      44.6468    999.6571     0.0406     0.0722    45.5577
min   -1734.4110      1.1026     0.0226     0.0329    15.0000
25%      -2.4723      7.4196     0.0383     0.2064    86.0000
50%      -2.0036     13.3513     0.0538     0.2449   104.0000
75%      -1.4605     18.8109     0.0782     0.2973   137.0000
max       0.6282  40854.6073     0.5309     0.8045   365.0000
corr:
         skew  kurt  svix_lb   vol
skew     1.00 -0.98     0.02  0.12
kurt    -0.98  1.00    -0.02 -0.10
svix_lb  0.02 -0.02     1.00  0.95
vol      0.12 -0.10     0.95  1.00
row                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year [2020, 2021, 2022, 2023, 2024, 2025, 2026]
stack alone                         42.1% 2.56 -11.0% | IS  42.9% 2.70  -7.0% | OOS  41.1% 2.40  -9.3% | ex-2020  38.2% 2.45 | ex best 10 days  34.3% 2.29 | +73% +15% +60% +34% +4% +62% +67%
MAIN (max CAGR, IS Sharpe >= 3.1)   67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%

=== 15: risk-neutral skewness / kurtosis gate (weekly) ===
  skew IS cut-offs: next-5d stream P&L by tercile (IS cut-offs -2.147 / -1.269), bp
    IS  T1.0 n  321 med   24.8 mean   33.9 p5  -136.1 hit 60% | T2.0 n  321 med   46.9 mean   61.1 p5  -150.1 hit 70% | T3.0 n  319 med   82.1 mean  118.4 p5  -168.1 hit 72%
    OOS T1.0 n  452 med   53.2 mean   89.9 p5  -195.6 hit 67% | T2.0 n  283 med   36.0 mean   49.0 p5  -297.2 hit 60% | T3.0 n   10 med  -19.9 mean   76.2 p5  -158.0 hit 50%
  worst IS tercile (median): T1

== 15 skew IS cut-offs: worst tercile T1 -> stack 50%: stack on 77% avg exposure, 46% of days cut, 95 changes
  gated stack alone [20 bp/chg]     31.4% 2.32  -8.0% | IS  37.2% 2.57  -7.0% | OOS  24.3% 1.97  -8.0% | ex-2020  27.1% 2.20 | ex best 10 days  24.3% 2.02 | +67% +8% +59% +27% +4% +39% +34%
  main weights, gated stack [20 bp/chg]  57.8% 2.78 -12.6% | IS  72.8% 3.01  -9.4% | OOS  40.4% 2.46 -12.6% | ex-2020  47.8% 2.59 | ex best 10 days  46.1% 2.50 | +151% +20% +69% +86% +36% +49% +36%
  refit mix, gated stack [20 bp/chg]  54.3% 2.86 -11.9% | IS  67.7% 3.10  -9.0% | OOS  38.6% 2.51 -11.9% | ex-2020  45.4% 2.68 | ex best 10 days  43.8% 2.59 | +135% +18% +68% +79% +30% +50% +36%
    overlays: shares 70%, buyback 20%, bull call 4%, btc sleeve gated 12%, btc sleeve 18%, btc capitulation 42%
  refit mix, gated stack [2 bp/chg]  57.6% 2.88 -12.2% | IS  71.4% 3.10  -9.4% | OOS  41.5% 2.58 -12.2% | ex-2020  48.2% 2.71 | ex best 10 days  46.5% 2.61 | +143% +20% +70% +83% +35% +51% +39%

== 15 skew IS cut-offs: worst tercile T1 -> stack 0%: stack on 54% avg exposure, 46% of days cut, 95 changes
  gated stack alone [20 bp/chg]     21.3% 1.75  -8.6% | IS  31.6% 2.29  -7.4% | OOS   9.2% 0.93  -8.6% | ex-2020  16.6% 1.54 | ex best 10 days  14.7% 1.38 | +60% +2% +59% +20% +3% +18% +7%
  main weights, gated stack [20 bp/chg]  48.6% 2.46 -12.8% | IS  68.3% 2.88  -9.4% | OOS  26.6% 1.81 -12.8% | ex-2020  38.6% 2.22 | ex best 10 days  37.5% 2.16 | +144% +15% +68% +81% +35% +31% +15%
  refit mix, gated stack [20 bp/chg]  37.1% 2.58 -10.2% | IS  51.6% 3.10  -6.8% | OOS  20.5% 1.79 -10.2% | ex-2020  30.3% 2.37 | ex best 10 days  29.4% 2.29 | +97% +11% +62% +55% +25% +25% +12%
    overlays: shares 50%, buyback 18%, noise long 18%, bull call 2%, btc sleeve gated 10%, btc sleeve 18%, btc capitulation 20%
  refit mix, gated stack [2 bp/chg]  45.5% 2.67 -11.3% | IS  62.0% 3.10  -9.0% | OOS  26.7% 2.02 -11.3% | ex-2020  37.0% 2.47 | ex best 10 days  36.1% 2.39 | +123% +14% +71% +67% +31% +33% +17%
  kurt IS cut-offs: next-5d stream P&L by tercile (IS cut-offs 6.334 / 14.94), bp
    IS  T1.0 n  324 med  105.8 mean  129.0 p5  -172.1 hit 74% | T2.0 n  321 med   33.2 mean   50.2 p5  -139.6 hit 68% | T3.0 n  316 med   25.4 mean   32.8 p5  -136.1 hit 60%
    OOS T1.0 n   10 med  -19.9 mean   76.2 p5  -158.0 hit 50% | T2.0 n  268 med   39.8 mean   51.8 p5  -293.8 hit 64% | T3.0 n  467 med   52.9 mean   87.0 p5  -208.7 hit 65%
  worst IS tercile (median): T3

== 15 kurt IS cut-offs: worst tercile T3 -> stack 50%: stack on 77% avg exposure, 46% of days cut, 105 changes
  gated stack alone [20 bp/chg]     31.2% 2.34  -7.6% | IS  36.7% 2.53  -7.0% | OOS  24.6% 2.08  -7.6% | ex-2020  26.7% 2.21 | ex best 10 days  24.1% 2.04 | +68% +9% +59% +24% +2% +40% +35%
  main weights, gated stack [20 bp/chg]  57.9% 2.80 -12.7% | IS  72.6% 3.00  -9.4% | OOS  40.8% 2.53 -12.7% | ex-2020  47.7% 2.61 | ex best 10 days  46.2% 2.52 | +154% +20% +69% +83% +35% +51% +37%
  refit mix, gated stack [20 bp/chg]  54.0% 2.88 -11.8% | IS  67.0% 3.10  -9.1% | OOS  38.7% 2.59 -11.8% | ex-2020  44.9% 2.71 | ex best 10 days  43.7% 2.62 | +137% +18% +69% +74% +28% +52% +37%
    overlays: shares 70%, buyback 20%, bull call 4%, btc sleeve gated 12%, btc sleeve 18%, btc capitulation 38%
  refit mix, gated stack [2 bp/chg]  57.3% 2.92 -12.0% | IS  70.3% 3.10  -9.4% | OOS  41.9% 2.69 -12.0% | ex-2020  48.0% 2.76 | ex best 10 days  46.3% 2.66 | +141% +20% +70% +80% +33% +54% +40%

== 15 kurt IS cut-offs: worst tercile T3 -> stack 0%: stack on 54% avg exposure, 46% of days cut, 105 changes
  gated stack alone [20 bp/chg]     20.9% 1.76  -8.3% | IS  30.6% 2.21  -7.1% | OOS   9.6% 1.04  -8.3% | ex-2020  15.9% 1.53 | ex best 10 days  14.4% 1.39 | +63% +2% +59% +14% -0% +22% +9%
  main weights, gated stack [20 bp/chg]  48.8% 2.49 -12.8% | IS  67.9% 2.86  -9.4% | OOS  27.5% 1.92 -12.8% | ex-2020  38.4% 2.24 | ex best 10 days  37.7% 2.18 | +149% +15% +68% +76% +34% +34% +16%
  refit mix, gated stack [20 bp/chg]  35.1% 2.63  -9.5% | IS  48.2% 3.10  -6.4% | OOS  19.8% 1.91  -9.5% | ex-2020  28.5% 2.41 | ex best 10 days  27.7% 2.34 | +92% +11% +58% +49% +22% +26% +12%
    overlays: shares 48%, buyback 16%, noise long 24%, bull call 2%, btc sleeve gated 10%, btc sleeve 16%, btc capitulation 20%
  refit mix, gated stack [2 bp/chg]  43.2% 2.73 -10.7% | IS  57.9% 3.10  -8.9% | OOS  26.2% 2.17 -10.7% | ex-2020  35.2% 2.54 | ex best 10 days  34.3% 2.44 | +115% +14% +69% +58% +26% +36% +18%
  skew trailing-252d rank: next-5d stream P&L by tercile (IS cut-offs 0.3333 / 0.6667), bp
    IS  T1.0 n  401 med   25.4 mean   26.2 p5  -154.4 hit 62% | T2.0 n  126 med   26.7 mean   46.9 p5   -96.8 hit 62% | T3.0 n  309 med   68.3 mean   91.7 p5  -175.6 hit 72%
    OOS T1.0 n  256 med   62.8 mean   85.7 p5  -215.8 hit 66% | T2.0 n  260 med   35.5 mean   84.3 p5  -178.7 hit 67% | T3.0 n  229 med   42.3 mean   49.7 p5  -303.8 hit 60%
  worst IS tercile (median): T1

== 15 skew trailing-252d rank: worst tercile T1 -> stack 50%: stack on 80% avg exposure, 39% of days cut, 91 changes
  gated stack alone [20 bp/chg]     34.6% 2.39  -8.0% | IS  37.5% 2.59  -7.0% | OOS  30.9% 2.15  -8.0% | ex-2020  30.3% 2.28 | ex best 10 days  27.1% 2.10 | +70% +10% +59% +24% +5% +45% +47%
  main weights, gated stack [20 bp/chg]  61.1% 2.85 -12.6% | IS  73.1% 3.02  -9.4% | OOS  46.9% 2.62 -12.6% | ex-2020  51.1% 2.67 | ex best 10 days  49.3% 2.58 | +155% +22% +69% +82% +38% +56% +48%
  refit mix, gated stack [20 bp/chg]  57.8% 2.91 -12.1% | IS  68.2% 3.10  -9.3% | OOS  45.4% 2.66 -12.1% | ex-2020  49.2% 2.75 | ex best 10 days  47.2% 2.65 | +136% +19% +69% +78% +32% +58% +48%
    overlays: shares 68%, buyback 22%, bull call 4%, btc sleeve gated 12%, btc sleeve 18%, btc capitulation 42%
  refit mix, gated stack [2 bp/chg]  60.8% 2.94 -12.1% | IS  71.4% 3.10  -9.3% | OOS  48.1% 2.73 -12.1% | ex-2020  51.5% 2.78 | ex best 10 days  49.6% 2.68 | +146% +22% +70% +80% +37% +59% +49%
  kurt trailing-252d rank: next-5d stream P&L by tercile (IS cut-offs 0.3333 / 0.6667), bp
    IS  T1.0 n  259 med   77.6 mean  100.2 p5  -169.1 hit 73% | T2.0 n  189 med   18.7 mean   26.3 p5  -195.8 hit 60% | T3.0 n  388 med   29.1 mean   35.6 p5  -115.1 hit 64%
    OOS T1.0 n  250 med   33.5 mean   49.5 p5  -288.7 hit 63% | T2.0 n  245 med   43.6 mean   78.6 p5  -200.0 hit 63% | T3.0 n  250 med   62.8 mean   94.5 p5  -221.8 hit 68%
  worst IS tercile (median): T2

== 15 kurt trailing-252d rank: worst tercile T2 -> stack 50%: stack on 87% avg exposure, 26% of days cut, 114 changes
  gated stack alone [20 bp/chg]     36.8% 2.51 -12.3% | IS  40.1% 2.70  -7.0% | OOS  32.6% 2.28  -9.2% | ex-2020  31.8% 2.36 | ex best 10 days  29.4% 2.23 | +78% +15% +51% +30% -2% +51% +57%
  main weights, gated stack [20 bp/chg]  62.1% 2.90 -13.7% | IS  74.6% 3.07  -9.4% | OOS  47.4% 2.68 -13.7% | ex-2020  51.5% 2.70 | ex best 10 days  50.2% 2.64 | +163% +25% +63% +85% +31% +60% +53%
  refit mix, gated stack [20 bp/chg]  61.0% 2.93 -13.3% | IS  73.1% 3.10  -9.0% | OOS  46.7% 2.70 -13.3% | ex-2020  50.5% 2.72 | ex best 10 days  49.4% 2.67 | +160% +25% +61% +83% +29% +60% +53%
    overlays: shares 70%, buyback 20%, bull call 4%, btc sleeve gated 18%, btc sleeve 18%, btc capitulation 44%
  refit mix, gated stack [2 bp/chg]  64.6% 2.96 -13.5% | IS  76.9% 3.10  -9.4% | OOS  49.9% 2.77 -13.5% | ex-2020  53.6% 2.76 | ex best 10 days  52.3% 2.70 | +169% +27% +64% +87% +33% +62% +57%
  skew daily: next-5d stream P&L by tercile (IS cut-offs -2.146 / -1.302), bp
    IS  T1 n  322 med   28.1 mean   32.2 p5  -174.9 hit 62% | T2 n  321 med   31.4 mean   51.2 p5  -126.5 hit 65% | T3 n  322 med  104.7 mean  127.6 p5  -131.4 hit 74%
    OOS T1 n  405 med   51.6 mean   77.4 p5  -229.3 hit 65% | T2 n  325 med   48.9 mean   71.1 p5  -244.0 hit 65% | T3 n   15 med  -40.0 mean   53.3 p5  -338.1 hit 47%

== 15 skew daily: worst tercile T1 -> stack 50%: stack on 78% avg exposure, 43% of days cut, 245 changes
  gated stack alone [20 bp/chg]     28.9% 2.12  -9.6% | IS  34.6% 2.42  -7.0% | OOS  21.9% 1.71  -9.6% | ex-2020  24.7% 1.98 | ex best 10 days  21.7% 1.79 | +63% +5% +58% +25% -2% +37% +36%
  main weights, gated stack [20 bp/chg]  55.3% 2.66 -13.1% | IS  70.4% 2.93  -9.4% | OOS  37.9% 2.28 -13.1% | ex-2020  45.5% 2.47 | ex best 10 days  43.8% 2.38 | +146% +17% +68% +83% +30% +47% +38%
  refit mix, gated stack [20 bp/chg]  46.8% 2.77 -11.6% | IS  58.8% 3.10  -8.9% | OOS  32.7% 2.30 -11.6% | ex-2020  39.3% 2.62 | ex best 10 days  37.7% 2.50 | +113% +14% +69% +63% +19% +46% +35%
    overlays: shares 62%, buyback 20%, noise long 6%, bull call 4%, btc sleeve gated 10%, btc sleeve 16%, btc capitulation 24%
  refit mix, gated stack [2 bp/chg]  56.6% 2.87 -12.3% | IS  69.7% 3.10  -9.4% | OOS  41.2% 2.54 -12.3% | ex-2020  47.8% 2.72 | ex best 10 days  45.8% 2.60 | +136% +20% +70% +82% +30% +52% +43%

=== 16: SVIX lower bound -> QQQ shares overlay ===
  SVIX LB vs QQQ: next-20d stream P&L by tercile (IS cut-offs 0.0531 / 0.08171), bp
    IS  T1.0 n  322 med  223.2 mean  156.5 p5  -601.8 hit 68% | T2.0 n  321 med  224.7 mean   95.2 p5 -1137.3 hit 60% | T3.0 n  321 med  432.5 mean  311.6 p5  -947.5 hit 67%
    OOS T1.0 n  514 med  166.3 mean  116.2 p5  -852.2 hit 66% | T2.0 n  169 med  141.3 mean  118.2 p5  -822.6 hit 62% | T3.0 n   47 med  532.6 mean  576.0 p5  -469.2 hit 72%
  SVIX LB vs stack: next-5d stream P&L by tercile (IS cut-offs 0.0531 / 0.08171), bp
    IS  T1.0 n  322 med   28.1 mean   31.2 p5  -135.9 hit 62% | T2.0 n  321 med   50.2 mean   81.9 p5  -109.7 hit 69% | T3.0 n  321 med   75.5 mean   98.5 p5  -176.5 hit 70%
    OOS T1.0 n  514 med   43.3 mean   65.7 p5  -219.7 hit 64% | T2.0 n  174 med   64.0 mean   91.7 p5  -205.6 hit 66% | T3.0 n   57 med   53.8 mean   97.5 p5  -296.5 hit 67%
  active: top IS tercile 21%, above 252d median 43% of days
MAIN + QQQ shares when SVIX LB top tercile  67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%
    overlays: shares 72%, buyback 22%, bull call 4%, btc sleeve gated 18%, btc sleeve 20%, btc capitulation 44%; max use 98%
    same, 5 bp per stack change     66.3% 2.94 -12.6% | IS  76.4% 3.07  -9.4% | OOS  54.3% 2.76 -12.6% | ex-2020  56.4% 2.77 | ex best 10 days  54.1% 2.68 | +157% +25% +69% +89% +35% +69% +61%
MAIN + QQQ shares when SVIX LB > 252d median  67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%
    overlays: shares 72%, buyback 22%, bull call 4%, btc sleeve gated 18%, btc sleeve 20%, btc capitulation 44%; max use 98%
    same, 5 bp per stack change     66.3% 2.94 -12.6% | IS  76.4% 3.07  -9.4% | OOS  54.3% 2.76 -12.6% | ex-2020  56.4% 2.77 | ex best 10 days  54.1% 2.68 | +157% +25% +69% +89% +35% +69% +61%
MAIN + QQQ shares every day (control)  67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%
    overlays: shares 72%, buyback 22%, bull call 4%, btc sleeve gated 18%, btc sleeve 20%, btc capitulation 44%; max use 98%
    same, 5 bp per stack change     66.3% 2.94 -12.6% | IS  76.4% 3.07  -9.4% | OOS  54.3% 2.76 -12.6% | ex-2020  56.4% 2.77 | ex best 10 days  54.1% 2.68 | +157% +25% +69% +89% +35% +69% +61%

== 16 SVIX LB top IS tercile: 50% of stack -> QQQ shares: stack on 89% avg exposure, 21% of days cut, 98 changes
  gated stack alone [20 bp/chg]     38.4% 2.04 -12.1% | IS  35.7% 1.88 -12.1% | OOS  42.0% 2.28  -9.4% | ex-2020  34.9% 2.07 | ex best 10 days  28.5% 1.72 | +66% +18% +33% +34% +4% +64% +69%
  main weights, gated stack [20 bp/chg]  63.0% 2.64 -16.8% | IS  68.8% 2.63 -16.8% | OOS  55.8% 2.68 -12.5% | ex-2020  54.0% 2.53 | ex best 10 days  50.3% 2.36 | +143% +29% +44% +90% +35% +71% +64%
  refit mix, gated stack [20 bp/chg]  23.0% 2.83  -5.2% | IS  25.7% 3.10  -5.2% | OOS  19.7% 2.48  -4.4% | ex-2020  21.3% 2.80 | ex best 10 days  18.8% 2.65 | +36% +14% +26% +30% +13% +25% +22%
    overlays: shares 26%, buyback 6%, noise long 52%, rsi2 14%, btc sleeve gated 2%, btc sleeve 10%, btc capitulation 6%
  refit mix, gated stack [2 bp/chg]  30.7% 2.88  -8.6% | IS  34.5% 3.10  -8.6% | OOS  25.8% 2.59  -5.7% | ex-2020  28.0% 2.86 | ex best 10 days  24.8% 2.68 | +51% +16% +36% +40% +15% +35% +28%

== 16 SVIX LB top IS tercile: 100% of stack -> QQQ shares: stack on 79% avg exposure, 21% of days cut, 98 changes
  gated stack alone [20 bp/chg]     33.9% 1.46 -22.4% | IS  27.6% 1.14 -22.4% | OOS  42.5% 2.00  -9.7% | ex-2020  31.1% 1.54 | ex best 10 days  21.0% 1.06 | +56% +20% +9% +34% +4% +66% +69%
  main weights, gated stack [20 bp/chg]  58.1% 2.17 -24.5% | IS  59.9% 2.05 -24.5% | OOS  55.9% 2.41 -12.5% | ex-2020  50.3% 2.13 | ex best 10 days  44.5% 1.87 | +126% +32% +21% +90% +35% +72% +64%
  refit mix, gated stack [20 bp/chg] (IS Sharpe 3.1 infeasible: max Sharpe)  38.7% 2.11 -17.5% | IS  41.0% 2.04 -17.5% | OOS  35.7% 2.26  -9.1% | ex-2020  33.5% 2.08 | ex best 10 days  29.3% 1.79 | +81% +24% +19% +53% +26% +42% +39%
    overlays: shares 20%, buyback 18%, noise long 18%, bull call 2%, rsi2 18%, btc sleeve gated 18%, btc sleeve 16%, btc capitulation 16%
  refit mix, gated stack [2 bp/chg] (IS Sharpe 3.1 infeasible: max Sharpe)  40.4% 2.19 -17.5% | IS  43.1% 2.12 -17.5% | OOS  37.1% 2.33  -9.1% | ex-2020  35.1% 2.17 | ex best 10 days  30.9% 1.88 | +84% +26% +23% +54% +27% +43% +42%

== 16 SVIX LB > 252d median: 50% of stack -> QQQ shares: stack on 79% avg exposure, 43% of days cut, 92 changes
  gated stack alone [20 bp/chg]     30.1% 1.75 -15.4% | IS  30.4% 1.80 -15.4% | OOS  29.7% 1.69 -10.3% | ex-2020  25.7% 1.57 | ex best 10 days  22.1% 1.43 | +66% +18% +15% +33% +7% +45% +40%
  main weights, gated stack [20 bp/chg]  55.5% 2.40 -13.7% | IS  64.2% 2.54 -13.7% | OOS  44.9% 2.22 -12.2% | ex-2020  45.2% 2.16 | ex best 10 days  43.3% 2.11 | +153% +29% +26% +90% +39% +55% +42%
  refit mix, gated stack [20 bp/chg] (IS Sharpe 3.1 infeasible: max Sharpe)  20.5% 2.58  -4.6% | IS  24.0% 2.91  -4.6% | OOS  16.2% 2.13  -4.6% | ex-2020  17.6% 2.39 | ex best 10 days  16.4% 2.32 | +43% +14% +17% +26% +12% +21% +16%
    overlays: shares 30%, buyback 6%, noise long 34%, bull call 2%, rsi2 32%, btc sleeve 12%, btc capitulation 4%
  refit mix, gated stack [2 bp/chg] (IS Sharpe 3.1 infeasible: max Sharpe)  19.5% 2.61  -4.4% | IS  22.7% 2.95  -4.4% | OOS  15.5% 2.16  -4.1% | ex-2020  16.9% 2.43 | ex best 10 days  15.5% 2.36 | +40% +14% +17% +24% +12% +20% +15%

== 16 SVIX LB > 252d median: 100% of stack -> QQQ shares: stack on 57% avg exposure, 43% of days cut, 92 changes
  gated stack alone [20 bp/chg]     18.1% 0.90 -33.9% | IS  18.1% 0.91 -33.9% | OOS  18.1% 0.88 -21.1% | ex-2020  13.4% 0.71 | ex best 10 days   9.2% 0.54 | +58% +19% -19% +32% +10% +30% +16%
  main weights, gated stack [20 bp/chg]  43.7% 1.71 -27.2% | IS  51.3% 1.89 -27.2% | OOS  34.4% 1.47 -16.9% | ex-2020  33.1% 1.42 | ex best 10 days  31.3% 1.39 | +146% +31% -8% +89% +41% +40% +23%
  refit mix, gated stack [20 bp/chg] (IS Sharpe 3.1 infeasible: max Sharpe)  27.3% 1.66 -17.9% | IS  32.5% 1.86 -17.9% | OOS  21.0% 1.39 -11.4% | ex-2020  20.9% 1.39 | ex best 10 days  19.4% 1.32 | +84% +23% -2% +47% +28% +23% +13%
    overlays: shares 18%, buyback 16%, noise long 16%, bull call 2%, rsi2 14%, cef cheap 14%, btc sleeve gated 14%, btc sleeve 14%, btc capitulation 16%
  refit mix, gated stack [2 bp/chg] (IS Sharpe 3.1 infeasible: max Sharpe)  29.4% 1.76 -17.5% | IS  34.4% 1.94 -17.5% | OOS  23.3% 1.50 -11.3% | ex-2020  22.9% 1.48 | ex best 10 days  21.3% 1.42 | +87% +25% -1% +48% +30% +26% +15%
```
