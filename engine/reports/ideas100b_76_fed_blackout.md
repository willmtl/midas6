# Idea 76: Fed speech blackout window

**Verdict: REFUTED.** The pre-FOMC speech blackout does not change stack P&L in a way that holds in both halves. Gating on it hurts the main strategy.

Blackout = from the second Saturday before the meeting through the decision day. 54 meetings 2020-26. "Body" = the blackout minus the day before the decision and the decision day itself.

Stack stream per session (bp):

| | IS 2020-23 | OOS 2024+ |
|---|---|---|
| Blackout body | median 5.9 / mean 6.5 | median 10.5 / mean 22.4 |
| Outside | median 9.5 / mean 15.8 | median 4.1 / mean 13.3 |

The sign flips between halves.

QQQ per session (bp):

| | IS 2020-23 | OOS 2024+ |
|---|---|---|
| Blackout body | median 29.9, but mean -1.9 | median 25.9 / mean 19.4 |
| Outside | median 9.4 | median 11.6 / mean 5.7 |

- The IS mean is negative because the body caught the 2020 and 2022 selloffs. Compounded per meeting, QQQ over the body: IS median +0.20% (hit 53%) vs OOS +0.82% (hit 67%). Weak, and not a lead.
- The known pre-FOMC drift sits on the decision day (stack IS median +25 bp), not in the blackout body. The day before the decision is weak in both halves: stack median 0.0 / -9.4 bp.

Gates (main strategy 67.3 CAGR / 2.97 Sharpe / -12.5 DD):
- Stack 50% inside the body: refit 60.8 / 2.87, OOS 46.8 / 2.55. Worse.
- Stack 50% outside the blackout: refit 32.6 / 3.00. That just cuts exposure, so it is not evidence.

Variants: 2 gates, plus the per-session splits.

## Output

```
shell shorts book: peak gross 1.66 since 2020 (sleeve scaled to 1 at that peak)
row                                full CAGR / Sharpe / DD | IS | OOS | ex-2020 | ex best 10 days of the mix | CAGR by year [2020, 2021, 2022, 2023, 2024, 2025, 2026]
stack alone                         42.1% 2.56 -11.0% | IS  42.9% 2.70  -7.0% | OOS  41.1% 2.40  -9.3% | ex-2020  38.2% 2.45 | ex best 10 days  34.3% 2.29 | +73% +15% +60% +34% +4% +62% +67%
MAIN (max CAGR, IS Sharpe >= 3.1)   67.3% 2.97 -12.5% | IS  77.4% 3.10  -9.4% | OOS  55.3% 2.80 -12.5% | ex-2020  57.4% 2.81 | ex best 10 days  55.0% 2.71 | +159% +26% +70% +90% +36% +70% +62%
decision days: 57 (2020-01-29 .. 2026-12-09): 200129 200303 200315 200429 200610 200729 200916 201105 201216 210127 210317 210428 210616 210728 210922 211103 211215 220126 220316 220504 220615 220727 220921 221102 221214 230201 230322 230503 230614 230726 230920 231101 231213 240131 240320 240501 240612 240731 240918 241107 241218 250129 250319 250507 250618 250730 250917 251029 251210 260128 260318 260429 260617 260729 260916 261028 261209
sessions: blackout body 320, day before decision 54, decision day 54, of 1714
  QQQ per session (bp): 
    IS 2020-23: body n 178 med  29.9 mean  -1.9 hit 57% (mean ex 5 largest |r|   7.1) | day before n 30 med  16.4 mean  18.3 hit 60% (mean ex 5 largest |r|  16.2) | decision n 30 med  63.8 mean  62.7 hit 60% (mean ex 5 largest |r|  29.6) | outside n 727 med   9.4 mean   7.9 hit 54% (mean ex 5 largest |r|   7.5)
    OOS 2024+: body n 142 med  25.9 mean  19.4 hit 60% (mean ex 5 largest |r|  22.9) | day before n 24 med -12.0 mean -13.1 hit 46% (mean ex 5 largest |r|  -9.7) | decision n 24 med  23.3 mean   1.5 hit 58% (mean ex 5 largest |r|  18.1) | outside n 554 med  11.6 mean   5.7 hit 56% (mean ex 5 largest |r|   5.6)
  stack stream per session (bp): 
    IS 2020-23: body n 178 med   5.9 mean   6.5 hit 54% (mean ex 5 largest |r|   4.8) | day before n 30 med   0.0 mean -10.7 hit 50% (mean ex 5 largest |r|   3.6) | decision n 30 med  25.1 mean  58.0 hit 63% (mean ex 5 largest |r|  21.8) | outside n 727 med   9.5 mean  15.8 hit 58% (mean ex 5 largest |r|  15.8)
    OOS 2024+: body n 142 med  10.5 mean  22.4 hit 62% (mean ex 5 largest |r|  17.2) | day before n 24 med  -9.4 mean -15.8 hit 42% (mean ex 5 largest |r|  -2.5) | decision n 24 med  10.6 mean  13.6 hit 67% (mean ex 5 largest |r|   8.7) | outside n 559 med   4.1 mean  13.3 hit 55% (mean ex 5 largest |r|  14.2)
  blackout body, compounded per meeting
    q     IS <2024 : n  30 med  +0.20% p10  -5.27% p90  +3.51% mean  -0.13% hit 53%
    q     OOS 2024+: n  24 med  +0.82% p10  -1.72% p90  +4.26% mean  +1.14% hit 67%
    q     all      : n  54 med  +0.74% p10  -2.95% p90  +3.87% mean  +0.43% hit 59%
    s     IS <2024 : n  30 med  +0.50% p10  -1.96% p90  +2.97% mean  +0.38% hit 60%
    s     OOS 2024+: n  24 med  +1.08% p10  -0.95% p90  +3.71% mean  +1.33% hit 79%
    s     all      : n  54 med  +0.77% p10  -1.20% p90  +3.31% mean  +0.80% hit 69%
  blackout body vs stack: next-1d P&L, flag on vs off (bp)
    IS  off n  787 med     9.7 mean    16.4 p5   -99.8 hit 58% | on  n  178 med     5.9 mean     6.5 p5  -152.6 hit 54%
    OOS off n  607 med     4.0 mean    12.2 p5  -141.0 hit 55% | on  n  142 med    10.5 mean    22.4 p5   -88.1 hit 62%

== 76a stack 50% inside the blackout body: stack on 91% avg exposure, 19% of days cut, 108 changes
  gated stack alone [20 bp/chg]     35.7% 2.38 -11.0% | IS  38.8% 2.69  -6.4% | OOS  31.8% 2.03  -9.4% | ex-2020  32.2% 2.28 | ex best 10 days  28.3% 2.09 | +64% +12% +57% +33% -1% +50% +55%
  main weights, gated stack [20 bp/chg]  61.7% 2.85 -13.1% | IS  73.8% 3.07  -9.4% | OOS  47.3% 2.54 -13.1% | ex-2020  52.3% 2.68 | ex best 10 days  49.8% 2.58 | +147% +23% +68% +89% +31% +61% +52%
  refit mix, gated stack [20 bp/chg]  60.8% 2.87 -12.9% | IS  72.5% 3.10  -9.4% | OOS  46.8% 2.55 -12.9% | ex-2020  51.8% 2.71 | ex best 10 days  49.3% 2.61 | +142% +22% +69% +87% +29% +62% +52%
    overlays: shares 72%, buyback 22%, bull call 4%, btc sleeve gated 16%, btc sleeve 20%, btc capitulation 42%
  refit mix, gated stack [2 bp/chg]  64.1% 2.90 -13.4% | IS  76.7% 3.10 -11.7% | OOS  49.3% 2.61 -13.4% | ex-2020  54.7% 2.77 | ex best 10 days  51.8% 2.63 | +150% +23% +75% +91% +30% +67% +53%

== 76b stack 50% outside the blackout (body + last 2 days): stack on 63% avg exposure, 75% of days cut, 108 changes
  gated stack alone [20 bp/chg]     22.5% 2.24  -6.5% | IS  21.8% 2.16  -6.5% | OOS  23.4% 2.34  -5.8% | ex-2020  20.3% 2.12 | ex best 10 days  17.3% 1.92 | +39% +8% +28% +16% +6% +33% +33%
  main weights, gated stack [20 bp/chg]  51.5% 2.69  -9.4% | IS  60.1% 2.72  -8.9% | OOS  41.1% 2.72  -9.4% | ex-2020  43.2% 2.53 | ex best 10 days  40.7% 2.40 | +126% +20% +45% +76% +40% +47% +36%
  refit mix, gated stack [20 bp/chg]  32.6% 3.00  -5.8% | IS  36.9% 3.10  -5.4% | OOS  27.3% 2.88  -5.8% | ex-2020  28.9% 2.90 | ex best 10 days  26.9% 2.74 | +62% +13% +38% +43% +21% +35% +26%
    overlays: shares 40%, buyback 14%, noise long 26%, bull call 2%, btc sleeve gated 6%, btc sleeve 12%, btc capitulation 18%
  refit mix, gated stack [2 bp/chg]  36.5% 3.03  -6.3% | IS  41.3% 3.10  -5.7% | OOS  30.6% 2.95  -6.3% | ex-2020  32.2% 2.92 | ex best 10 days  30.2% 2.77 | +71% +15% +41% +48% +25% +38% +29%
```
