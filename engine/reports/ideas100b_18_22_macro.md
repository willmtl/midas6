# Ideas 18, 19, 20, 22: weekly macro gates on the stack (2026-12-26)

Main strategy for comparison: 67.3 / 2.97 / -12.5; IS 77.4 / 3.10; OOS 55.3 / 2.80; ex best 10 days 55.0 / 2.71.

**18 Initial-claims rise (4-week mean >= 1.15 x 26-week low) -> stack 50%: NEAR-MISS.**
- Results:
  - Refit: 57.9 / 3.04 / -11.6, OOS 52.3 / 2.97, ex best 10 days 48.0 / 2.79.
  - Main weights kept: 63.0 / 2.93, OOS 54.9 / 2.91.
  - Sharpe is higher everywhere, but CAGR is 9 points lower after the refit. The 0% version is 37.8 / 3.05; the 1.10 and 1.20 ratios are worse.
- There are only 10 episodes since 2020, one of which (2020) holds most of the IS cut days.
- The screen flips. In IS, flagged weeks were better for the stack (median +66 bp vs +46); in OOS they were worse (+14 bp vs +53, n 94).
- Worth checking again as a 50% cut with the main weights. Not a win under the rule.

**19 Weekly Economic Index, 13-week change < 0 -> stack 50% / 0%: REFUTED.**
- Flagged on 50% of days.
- The screen flips. In IS, flagged weeks were better (+63.9 bp vs +32.2); in OOS they were worse (+38.8 vs +59.0).
- Refit, 50%: 50.4 / 2.98, OOS 44.1 / 2.82. Refit, 0%: 22.6 / 2.86.

**20 Retail money-fund surge (4-week growth in the top IS decile) -> QQQ shares in weeks 5-8 after: REFUTED.**
- All 21 surge weeks are 2020-2023 and there are no active days OOS, so the signal can't be tested out of sample.
- IS screen: QQQ next 20 days +5.6% median when active vs +2.1% (n 188, mostly April-May 2020).
- As an overlay it gets 0% weight because capital is the binding constraint.
- As a swap of 50% of the stack into QQQ shares: 57.9 / 2.99, OOS 50.1 / 2.85. The OOS change comes only from the refit, since no OOS days are active.
- Note: the "QQQ next 20d / 60d from surge release" lines in the raw output are invalid (their mask covered every day after the first surge). The mask is fixed in the script, but the output was not rerun. The flag on/off screen below them is correct.

**22 Bank-credit contraction (13-week annualised growth < 0) -> stack 50% / 0%: REFUTED.**
- C&I plus credit-card loans:
  - The screen flips. In IS, flagged weeks had a +18.7 bp median vs +77.5; in OOS, +85.2 vs +40.7.
  - Refit at 2 bp: 48.8 / 2.81, OOS 38.1 / 2.42.
- Total loans:
  - There are no OOS episodes.
  - Refit, 50%: 62.4 / 2.99, OOS 54.0 / 2.84. The OOS change again comes only from the refit.

**Caveat for every gate here:** cutting the stack in IS lowers the refit's CAGR target, and a lower-CAGR mix has a slightly higher OOS Sharpe even when the signal never fires OOS (see ideas 20 and 22, total loans). OOS Sharpe gains of about 0.04 are therefore not evidence for the signal.

**Method:** `engine/experiments/ideas100b/n18_22_macro.py` (harness `mixh.py`).
- FRED series (latest vintage, not point-in-time) are re-dated to their release: claims and WEI +5 days, H.8 +9 days, retail money funds +10 days. Each is used from the next trading day.
- Gate: the stack S.G is scaled to 50% or 0%, with the rest in bills (or in QQQ shares for idea 20). Cost is 20 bp per unit change, with a 2 bp check.
- Refit: max CAGR subject to IS Sharpe >= 3.1, IS 2020-23, OOS 2024+.

```
shell shorts book: peak gross 1.66 since 2020 (sleeve scaled to 1 at that peak)
row                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year [2020, 2021, 2022, 2023, 2024, 2025, 2026]
stack alone                         42.1% 2.56 -11.0% | IS  42.9% 2.70  -7.0% | OOS  41.1% 2.40  -9.3% | ex-2020  38.2% 2.45 | ex best 10 days  34.3% 2.29 | +73% +15% +60% +34% +4% +62% +67%
MAIN (max CAGR, IS Sharpe >= 3.1)   67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%

=== 18: initial claims rise vs 26-week low ===
  ratio 1.10: 37% of days on, 21 episodes: 2020-03-20..2020-09-17, 2020-12-18..2021-02-18, 2021-02-26..2021-03-04, 2021-07-02..2021-07-08, 2021-07-16..2021-07-22, 2021-07-30..2021-08-26, 2021-10-08..2021-10-21, 2021-11-29..2021-12-02, 2022-01-14..2022-02-24, 2022-08-05..2022-09-01, 2022-12-02..2022-12-29, 2023-02-17..2023-04-27
  claims >= 1.10 x 26w low: next-5d P&L, flag on vs off (bp)
    IS  off n  554 med    44.6 mean    60.0 p5  -165.6 hit 66% | on  n  411 med    55.2 mean    84.3 p5  -129.8 hit 69%
    OOS off n  520 med    52.7 mean    83.9 p5  -211.1 hit 65% | on  n  225 med    37.0 mean    51.6 p5  -321.9 hit 62%

== 18 claims 4w mean >= 1.10 x 26w low -> stack 0%: stack on 63% avg exposure, 37% of days cut, 42 changes
  gated stack alone [20 bp/chg]     24.2% 2.04 -11.0% | IS  18.9% 1.77  -5.9% | OOS  31.2% 2.36  -6.0% | ex-2020  27.4% 2.19 | ex best 10 days  17.8% 1.71 | +3% +11% +46% +17% +1% +35% +68%
  main weights, gated stack [20 bp/chg]  54.1% 2.73  -9.1% | IS  57.9% 2.66  -9.0% | OOS  49.2% 2.87  -9.1% | ex-2020  50.0% 2.69 | ex best 10 days  43.0% 2.44 | +86% +24% +58% +75% +36% +51% +62%
  refit mix, gated stack [20 bp/chg]  30.2% 2.98  -5.0% | IS  32.8% 3.10  -4.8% | OOS  27.0% 2.83  -4.7% | ex-2020  29.1% 3.00 | ex best 10 days  24.6% 2.75 | +39% +15% +42% +38% +17% +30% +34%
    overlays: shares 38%, buyback 10%, noise long 42%, bull call 2%, btc sleeve gated 4%, btc sleeve 14%, btc capitulation 14%
  refit mix, gated stack [2 bp/chg]  32.8% 3.00  -5.3% | IS  35.3% 3.10  -5.3% | OOS  29.7% 2.87  -5.3% | ex-2020  31.9% 3.02 | ex best 10 days  26.9% 2.77 | +39% +17% +47% +41% +20% +33% +37%
  ratio 1.15: 18% of days on, 10 episodes: 2020-03-27..2020-09-17, 2021-10-15..2021-10-21, 2022-01-28..2022-02-10, 2023-03-10..2023-04-06, 2023-06-09..2023-08-03, 2023-08-11..2023-09-07, 2024-06-14..2024-08-22, 2024-10-25..2024-10-31, 2025-06-13..2025-07-10, 2026-06-12..2026-07-16
  claims >= 1.15 x 26w low: next-5d P&L, flag on vs off (bp)
    IS  off n  752 med    45.7 mean    59.5 p5  -162.9 hit 66% | on  n  213 med    66.0 mean   108.7 p5  -113.7 hit 70%
    OOS off n  651 med    52.9 mean    84.5 p5  -217.1 hit 66% | on  n   94 med    13.9 mean     2.9 p5  -388.7 hit 52%

== 18 claims 4w mean >= 1.15 x 26w low -> stack 0%: stack on 82% avg exposure, 18% of days cut, 20 changes
  gated stack alone [20 bp/chg]     31.3% 2.26 -11.0% | IS  25.1% 2.02  -8.9% | OOS  39.8% 2.55  -8.4% | ex-2020  34.4% 2.39 | ex best 10 days  24.0% 1.95 | +11% +15% +51% +25% +5% +57% +67%
  main weights, gated stack [20 bp/chg]  58.6% 2.81 -12.5% | IS  61.9% 2.75  -9.5% | OOS  54.4% 2.93 -12.5% | ex-2020  54.6% 2.77 | ex best 10 days  47.3% 2.54 | +90% +25% +63% +81% +38% +65% +61%
  refit mix, gated stack [20 bp/chg]  37.8% 3.05  -8.1% | IS  39.4% 3.10  -6.4% | OOS  35.8% 2.98  -8.1% | ex-2020  36.9% 3.06 | ex best 10 days  31.4% 2.81 | +44% +17% +51% +48% +21% +46% +42%
    overlays: shares 44%, buyback 14%, noise long 30%, bull call 2%, btc sleeve gated 6%, btc sleeve 14%, btc capitulation 18%
  refit mix, gated stack [2 bp/chg]  39.3% 3.05  -8.4% | IS  41.0% 3.10  -6.3% | OOS  37.1% 2.99  -8.4% | ex-2020  38.1% 3.05 | ex best 10 days  32.7% 2.81 | +48% +18% +52% +50% +23% +47% +43%

== 18 claims 4w mean >= 1.15 x 26w low -> stack 50%: stack on 91% avg exposure, 18% of days cut, 20 changes
  gated stack alone [20 bp/chg]     36.7% 2.50 -11.0% | IS  33.8% 2.50  -7.0% | OOS  40.5% 2.52  -8.4% | ex-2020  36.3% 2.46 | ex best 10 days  29.1% 2.22 | +39% +15% +55% +29% +5% +59% +67%
  main weights, gated stack [20 bp/chg]  63.0% 2.93 -12.5% | IS  69.5% 2.95  -9.4% | OOS  54.9% 2.91 -12.5% | ex-2020  56.0% 2.81 | ex best 10 days  51.1% 2.66 | +122% +26% +67% +86% +37% +68% +62%
  refit mix, gated stack [20 bp/chg]  57.9% 3.04 -11.6% | IS  62.5% 3.10  -9.0% | OOS  52.3% 2.97 -11.6% | ex-2020  52.6% 2.95 | ex best 10 days  48.0% 2.79 | +101% +23% +67% +74% +29% +69% +62%
    overlays: shares 68%, buyback 20%, bull call 4%, btc sleeve gated 10%, btc sleeve 18%, btc capitulation 34%
  refit mix, gated stack [2 bp/chg]  58.7% 3.04 -11.5% | IS  63.7% 3.10  -8.8% | OOS  52.5% 2.98 -11.5% | ex-2020  52.7% 2.94 | ex best 10 days  48.4% 2.79 | +108% +24% +66% +74% +30% +68% +63%
  ratio 1.20: 9% of days on, 3 episodes: 2020-03-27..2020-09-17, 2023-06-16..2023-07-20, 2024-06-28..2024-07-11
  claims >= 1.20 x 26w low: next-5d P&L, flag on vs off (bp)
    IS  off n  821 med    43.7 mean    59.0 p5  -154.4 hit 67% | on  n  144 med   102.1 mean   135.2 p5  -161.2 hit 71%
    OOS off n  736 med    50.0 mean    74.1 p5  -233.7 hit 65% | on  n    9 med    35.2 mean    83.1 p5  -329.3 hit 56%

== 18 claims 4w mean >= 1.20 x 26w low -> stack 0%: stack on 91% avg exposure, 9% of days cut, 6 changes
  gated stack alone [20 bp/chg]     33.9% 2.30 -11.0% | IS  29.6% 2.29  -7.0% | OOS  39.8% 2.35  -8.5% | ex-2020  37.5% 2.43 | ex best 10 days  26.5% 2.00 | +11% +15% +60% +34% +1% +62% +67%
  main weights, gated stack [20 bp/chg]  60.5% 2.82 -12.5% | IS  65.7% 2.87  -9.4% | OOS  54.0% 2.76 -12.5% | ex-2020  56.7% 2.79 | ex best 10 days  48.9% 2.55 | +90% +26% +70% +90% +33% +70% +62%
  refit mix, gated stack [20 bp/chg]  48.5% 2.96 -10.1% | IS  52.1% 3.10  -8.2% | OOS  44.1% 2.78 -10.1% | ex-2020  46.4% 2.95 | ex best 10 days  40.1% 2.70 | +65% +21% +65% +64% +21% +61% +54%
    overlays: shares 56%, buyback 16%, noise long 12%, bull call 4%, btc sleeve gated 12%, btc sleeve 14%, btc capitulation 22%
  refit mix, gated stack [2 bp/chg]  48.9% 2.97 -10.1% | IS  52.4% 3.10  -8.2% | OOS  44.4% 2.79 -10.1% | ex-2020  46.7% 2.95 | ex best 10 days  40.4% 2.71 | +65% +21% +65% +65% +22% +61% +54%

=== 19: Weekly Economic Index 13-week change < 0 ===
  on 50% of days; episodes: 2020-03-04..2020-03-05, 2020-03-20..2020-07-09, 2021-07-16..2022-02-24, 2022-03-04..2022-09-15, 2022-09-23..2023-03-16, 2023-03-24..2023-04-06, 2023-04-21..2023-04-27, 2023-05-05..2023-05-11, 2023-05-19..2023-06-08, 2023-06-16..2023-06-22, 2023-06-30..2023-07-13, 2023-12-22..2023-12-28, 2024-01-19..2024-02-08, 2024-02-16..2024-03-07, 2024-03-15..2024-04-18
  WEI 13w change < 0: next-5d P&L, flag on vs off (bp)
    IS  off n  425 med    32.2 mean    55.2 p5  -164.0 hit 65% | on  n  540 med    63.9 mean    82.3 p5  -136.2 hit 69%
    OOS off n  439 med    59.0 mean    91.4 p5  -216.6 hit 64% | on  n  306 med    38.8 mean    49.5 p5  -279.0 hit 65%

== 19 WEI 13w change < 0 -> stack 50%: stack on 75% avg exposure, 50% of days cut, 91 changes
  gated stack alone [20 bp/chg]     29.0% 2.39  -9.6% | IS  26.9% 2.54  -5.6% | OOS  31.6% 2.29  -9.2% | ex-2020  27.0% 2.34 | ex best 10 days  23.4% 2.10 | +44% +13% +27% +28% -0% +39% +66%
  main weights, gated stack [20 bp/chg]  57.1% 2.83 -10.4% | IS  64.7% 2.90  -9.2% | OOS  47.9% 2.75 -10.4% | ex-2020  48.8% 2.70 | ex best 10 days  46.0% 2.56 | +131% +25% +45% +86% +33% +50% +61%
  refit mix, gated stack [20 bp/chg]  50.4% 2.98  -9.0% | IS  55.4% 3.10  -8.4% | OOS  44.1% 2.82  -9.0% | ex-2020  43.8% 2.88 | ex best 10 days  41.6% 2.73 | +107% +21% +44% +70% +23% +51% +62%
    overlays: shares 64%, buyback 18%, bull call 4%, btc sleeve gated 10%, btc sleeve 16%, btc capitulation 32%
  refit mix, gated stack [2 bp/chg]  52.2% 3.03  -9.0% | IS  56.3% 3.10  -8.4% | OOS  47.1% 2.95  -9.0% | ex-2020  46.0% 2.94 | ex best 10 days  43.3% 2.78 | +105% +21% +44% +74% +26% +54% +64%

== 19 WEI 13w change < 0 -> stack 0%: stack on 50% avg exposure, 50% of days cut, 91 changes
  gated stack alone [20 bp/chg]     16.7% 1.65  -9.3% | IS  12.4% 1.52  -5.6% | OOS  22.5% 1.83  -9.3% | ex-2020  16.4% 1.69 | ex best 10 days  11.7% 1.29 | +19% +11% +0% +22% -5% +18% +64%
  main weights, gated stack [20 bp/chg]  47.3% 2.52  -9.2% | IS  52.6% 2.54  -9.1% | OOS  40.7% 2.51  -9.2% | ex-2020  40.4% 2.41 | ex best 10 days  37.0% 2.22 | +107% +23% +24% +81% +31% +33% +61%
  refit mix, gated stack [20 bp/chg]  22.6% 2.86  -5.0% | IS  25.0% 3.10  -5.0% | OOS  19.5% 2.54  -3.9% | ex-2020  20.5% 2.87 | ex best 10 days  18.4% 2.60 | +38% +13% +19% +33% +10% +20% +30%
    overlays: shares 32%, buyback 8%, noise long 42%, bull call 2%, rsi2 4%, cef cheap 2%, btc sleeve gated 2%, btc sleeve 10%, btc capitulation 10%
  refit mix, gated stack [2 bp/chg]  27.4% 2.97  -4.5% | IS  28.9% 3.10  -4.5% | OOS  25.5% 2.80  -4.2% | ex-2020  25.0% 2.98 | ex best 10 days  22.8% 2.71 | +46% +15% +21% +40% +14% +24% +39%

=== 20: retail money-fund surge -> QQQ shares weeks 5-8 later ===
  4w growth top IS decile >= 3.08%; surge weeks: 21: 2020-04-02, 2020-04-09, 2020-04-16, 2020-04-23, 2020-04-30, 2022-01-20, 2022-11-03, 2022-11-10, 2023-01-05, 2023-01-12, 2023-01-19, 2023-01-26, 2023-02-02, 2023-02-09, 2023-03-23, 2023-03-30, 2023-04-06, 2023-04-13, 2023-04-20, 2023-04-27, 2023-06-08
  active 11% of days
    QQQ next 20d from surge release, IS: n 942 med 2.79% | all days med 2.90%
    QQQ next 20d from surge release, OOS: n 749 med 1.69% | all days med 1.69%
    QQQ next 60d from surge release, IS: n 942 med 6.24% | all days med 6.52%
    QQQ next 60d from surge release, OOS: n 749 med 4.75% | all days med 4.75%
  surge weeks 5-8 active vs QQQ: next-20d P&L, flag on vs off (bp)
    IS  off n  777 med   205.5 mean   127.0 p5 -1010.6 hit 61% | on  n  188 med   559.4 mean   432.9 p5  -450.3 hit 80%
    OOS off n  730 med   169.2 mean   146.3 p5  -831.8 hit 66%
  surge weeks 5-8 active vs stack: next-5d P&L, flag on vs off (bp)
    IS  off n  777 med    47.5 mean    69.3 p5  -172.9 hit 67% | on  n  188 med    51.4 mean    74.6 p5   -92.2 hit 69%
    OOS off n  745 med    50.0 mean    74.2 p5  -236.5 hit 64%
MAIN + QQQ shares weeks 5-8 after money-fund surge  67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%
    overlays: shares 72%, buyback 22%, bull call 4%, btc sleeve gated 18%, btc sleeve 20%, btc capitulation 44%; max use 98%
    same, 5 bp per stack change     66.3% 2.94 -12.6% | IS  76.4% 3.07  -9.4% | OOS  54.3% 2.76 -12.6% | ex-2020  56.4% 2.77 | ex best 10 days  54.1% 2.68 | +157% +25% +69% +89% +35% +69% +61%

== 20 weeks 5-8 after surge: 50% of stack -> QQQ shares: stack on 94% avg exposure, 11% of days cut, 12 changes
  gated stack alone [20 bp/chg]     40.8% 2.46 -11.0% | IS  40.5% 2.51  -7.0% | OOS  41.1% 2.40  -9.3% | ex-2020  36.6% 2.34 | ex best 10 days  33.0% 2.18 | +74% +15% +47% +37% +4% +62% +67%
  main weights, gated stack [20 bp/chg]  65.7% 2.88 -12.5% | IS  74.3% 2.96  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  55.6% 2.70 | ex best 10 days  53.5% 2.62 | +159% +26% +58% +91% +36% +70% +62%
  refit mix, gated stack [20 bp/chg]  57.9% 2.99 -10.9% | IS  64.3% 3.10  -8.6% | OOS  50.1% 2.85 -10.9% | ex-2020  49.8% 2.83 | ex best 10 days  48.0% 2.74 | +130% +22% +56% +75% +26% +68% +60%
    overlays: shares 64%, buyback 18%, noise long 4%, bull call 4%, btc sleeve gated 10%, btc sleeve 16%, btc capitulation 32%
  refit mix, gated stack [2 bp/chg]  59.3% 3.00 -11.1% | IS  65.8% 3.10  -8.7% | OOS  51.2% 2.86 -11.1% | ex-2020  50.9% 2.84 | ex best 10 days  49.1% 2.74 | +133% +23% +57% +78% +26% +70% +61%

== 20 weeks 5-8 after surge: 100% of stack -> QQQ shares: stack on 89% avg exposure, 11% of days cut, 12 changes
  gated stack alone [20 bp/chg]     39.2% 2.22 -19.5% | IS  37.8% 2.09 -19.5% | OOS  41.1% 2.40  -9.3% | ex-2020  34.8% 2.07 | ex best 10 days  31.3% 1.93 | +75% +15% +34% +38% +4% +62% +67%
  main weights, gated stack [20 bp/chg]  64.0% 2.75 -12.9% | IS  71.2% 2.75 -12.9% | OOS  55.3% 2.80 -12.5% | ex-2020  53.7% 2.55 | ex best 10 days  51.9% 2.48 | +160% +26% +47% +92% +36% +70% +62%
  refit mix, gated stack [20 bp/chg]  32.6% 2.97  -6.1% | IS  36.5% 3.10  -6.0% | OOS  27.8% 2.79  -6.1% | ex-2020  29.2% 2.84 | ex best 10 days  27.0% 2.73 | +60% +15% +35% +45% +16% +38% +31%
    overlays: shares 36%, buyback 10%, noise long 46%, bull call 2%, rsi2 2%, btc sleeve gated 4%, btc sleeve 10%, btc capitulation 16%
  refit mix, gated stack [2 bp/chg]  34.7% 2.97  -6.6% | IS  39.0% 3.10  -6.5% | OOS  29.3% 2.79  -6.6% | ex-2020  31.1% 2.84 | ex best 10 days  28.7% 2.73 | +63% +15% +37% +49% +18% +39% +32%

=== 22: bank credit growth < 0 ===
  C&I + card loans: 13w annualised growth < 0 on 32% of days; episodes: 2020-03-04..2020-03-13, 2020-07-13..2021-11-12, 2023-04-17..2023-07-21, 2024-04-22..2024-05-17, 2024-05-28..2024-06-14, 2025-01-13..2025-05-23, 2025-06-02..2025-06-06, 2025-06-16..2025-06-27
  C&I + card loans growth < 0: next-5d P&L, flag on vs off (bp)
    IS  off n  550 med    77.5 mean    95.2 p5  -182.4 hit 73% | on  n  415 med    18.7 mean    37.5 p5  -133.4 hit 60%
    OOS off n  605 med    40.7 mean    61.3 p5  -257.3 hit 63% | on  n  140 med    85.2 mean   129.8 p5  -103.8 hit 71%

== 22 C&I + card loans 13w growth < 0 -> stack 50%: stack on 84% avg exposure, 32% of days cut, 16 changes
  gated stack alone [20 bp/chg]     35.1% 2.40 -11.0% | IS  37.2% 2.65  -7.0% | OOS  32.4% 2.11  -9.3% | ex-2020  32.1% 2.27 | ex best 10 days  28.1% 2.12 | +59% +9% +60% +32% -1% +41% +67%
  main weights, gated stack [20 bp/chg]  61.6% 2.86 -13.0% | IS  72.5% 3.04  -9.4% | OOS  48.7% 2.62 -13.0% | ex-2020  52.6% 2.69 | ex best 10 days  49.9% 2.59 | +143% +20% +70% +88% +30% +56% +62%
  refit mix, gated stack [20 bp/chg]  59.7% 2.91 -12.5% | IS  69.8% 3.10  -9.1% | OOS  47.5% 2.64 -12.5% | ex-2020  51.2% 2.74 | ex best 10 days  48.7% 2.65 | +136% +19% +69% +85% +27% +56% +62%
    overlays: shares 70%, buyback 20%, bull call 4%, btc sleeve gated 12%, btc sleeve 22%, btc capitulation 42%
  refit mix, gated stack [2 bp/chg]  59.9% 2.92 -12.8% | IS  69.3% 3.10  -9.6% | OOS  48.6% 2.67 -12.8% | ex-2020  52.1% 2.77 | ex best 10 days  49.1% 2.66 | +128% +18% +72% +86% +27% +60% +62%

== 22 C&I + card loans 13w growth < 0 -> stack 0%: stack on 68% avg exposure, 32% of days cut, 16 changes
  gated stack alone [20 bp/chg]     28.2% 2.06 -13.6% | IS  31.6% 2.40  -7.0% | OOS  24.0% 1.68 -13.6% | ex-2020  26.1% 1.95 | ex best 10 days  21.5% 1.74 | +45% +2% +60% +29% -6% +22% +67%
  main weights, gated stack [20 bp/chg]  56.0% 2.69 -13.9% | IS  67.6% 2.91  -9.4% | OOS  42.3% 2.37 -13.9% | ex-2020  47.9% 2.52 | ex best 10 days  44.7% 2.40 | +128% +15% +70% +86% +25% +43% +62%
  refit mix, gated stack [20 bp/chg]  48.0% 2.80 -12.7% | IS  57.1% 3.10  -8.8% | OOS  37.0% 2.38 -12.7% | ex-2020  41.7% 2.65 | ex best 10 days  39.2% 2.53 | +101% +11% +69% +67% +14% +41% +60%
    overlays: shares 64%, buyback 18%, noise long 4%, bull call 4%, btc sleeve gated 6%, btc sleeve 20%, btc capitulation 26%
  refit mix, gated stack [2 bp/chg]  48.8% 2.81 -12.3% | IS  57.7% 3.10  -8.8% | OOS  38.1% 2.42 -12.3% | ex-2020  42.7% 2.67 | ex best 10 days  40.0% 2.55 | +100% +11% +70% +70% +16% +43% +59%
  total loans: 13w annualised growth < 0 on 13% of days; episodes: 2020-07-13..2021-03-05, 2021-06-01..2021-07-23, 2023-06-20..2023-06-30, 2023-07-10..2023-07-14
  total loans growth < 0: next-5d P&L, flag on vs off (bp)
    IS  off n  749 med    51.5 mean    73.4 p5  -154.0 hit 68% | on  n  216 med    39.3 mean    59.8 p5  -156.9 hit 65%
    OOS off n  745 med    50.0 mean    74.2 p5  -236.5 hit 64%

== 22 total loans 13w growth < 0 -> stack 50%: stack on 94% avg exposure, 13% of days cut, 8 changes
  gated stack alone [20 bp/chg]     39.6% 2.51 -11.0% | IS  38.4% 2.63  -7.0% | OOS  41.1% 2.40  -9.3% | ex-2020  37.0% 2.41 | ex best 10 days  31.9% 2.23 | +60% +9% +60% +35% +4% +62% +67%
  main weights, gated stack [20 bp/chg]  65.0% 2.93 -12.5% | IS  73.0% 3.03  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  56.2% 2.77 | ex best 10 days  52.9% 2.67 | +143% +20% +70% +91% +36% +70% +62%
  refit mix, gated stack [20 bp/chg]  62.4% 2.99 -11.9% | IS  69.2% 3.10  -9.1% | OOS  54.0% 2.84 -11.9% | ex-2020  54.5% 2.84 | ex best 10 days  51.2% 2.73 | +132% +19% +69% +86% +32% +71% +63%
    overlays: shares 72%, buyback 20%, bull call 4%, btc sleeve gated 14%, btc sleeve 18%, btc capitulation 42%
  refit mix, gated stack [2 bp/chg]  62.9% 2.99 -12.1% | IS  69.8% 3.10  -9.4% | OOS  54.4% 2.84 -12.1% | ex-2020  55.1% 2.84 | ex best 10 days  51.7% 2.73 | +130% +19% +70% +88% +32% +72% +62%

== 22 total loans 13w growth < 0 -> stack 0%: stack on 87% avg exposure, 13% of days cut, 8 changes
  gated stack alone [20 bp/chg]     37.0% 2.40 -11.0% | IS  34.0% 2.42  -7.0% | OOS  41.1% 2.40  -9.3% | ex-2020  35.7% 2.35 | ex best 10 days  29.4% 2.11 | +47% +3% +60% +35% +4% +62% +67%
  main weights, gated stack [20 bp/chg]  62.6% 2.86 -12.5% | IS  68.6% 2.91  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  55.0% 2.73 | ex best 10 days  50.7% 2.59 | +128% +15% +70% +91% +36% +70% +62%
  refit mix, gated stack [20 bp/chg]  53.2% 2.99 -10.6% | IS  56.8% 3.10  -8.6% | OOS  48.7% 2.86 -10.6% | ex-2020  48.0% 2.89 | ex best 10 days  44.0% 2.74 | +96% +11% +68% +72% +25% +67% +58%
    overlays: shares 62%, buyback 18%, noise long 6%, bull call 4%, btc sleeve gated 8%, btc sleeve 16%, btc capitulation 30%
  refit mix, gated stack [2 bp/chg]  56.5% 2.99 -11.2% | IS  60.4% 3.10  -8.7% | OOS  51.6% 2.84 -11.2% | ex-2020  50.6% 2.87 | ex best 10 days  46.7% 2.74 | +105% +12% +70% +76% +25% +71% +63%
```
