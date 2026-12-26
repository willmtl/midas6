# New idea 70: product-launch keynotes (2026-12-26)

Script: `engine/experiments/ideas100b/n70_keynotes.py`. Keynote dates are a hand list: Apple September event 2015-2025, Nvidia GTC
spring keynote 2016-2025, Google I/O 2016-2025 (none in 2020). Implied move: the ATM straddle from `chain_eod` (16:15 mid) on the
close before the keynote, for the first expiry on or after the keynote, divided by spot. Realized move: |close at that expiry /
spot - 1|. Chains cover 2020 onward only (n 17). Drift is measured from the keynote-day close.

## Verdict: NEAR-MISS (straddle sale), REFUTED (sell-the-news drift)

- **Keynote-week straddle sale.** Median realized/implied is 0.70 in keynote weeks (n 17) against 0.91 in the two
  same-weekday control weeks before (n 34). Seller P&L / spot:
  - IS: median +0.14%, p10 -6.35%, p90 +2.40%, hit 64% (n 11).
  - OOS 2024+: median +2.05%, p10 -0.07%, hit 83% (n 6).
  - All: median +1.10%, mean +0.07%. The left tail (NVDA 2020 and 2021, GOOGL 2023 at 2-3x the implied move) eats the
    whole median edge.
  - Control weeks: median +0.21%, hit 53%.
  - Fills are at mid, there are 3 events a year, and the tail is fat. This is not a tradable sleeve. It is a weak hint
    that keynote weeks are slightly over-priced.
- **Sell-the-news drift.** The overall drift goes the other way: host minus QQQ over 5 sessions is median +0.93% IS
  (n 20) and +1.38% OOS (n 6), hit 65-67%. Split by host against that host's unconditional 5-session drift in the same
  years:
  - AAPL: -0.74% after the event vs +0.17% on any window, hit 33% (a real sell-the-news, n 9).
  - NVDA: +2.99% vs +0.57%, hit 89% (n 9).
  - GOOGL: +1.25% vs +0.14% (n 8).
  - The signs are opposite across hosts and there are 8-9 events per host, so this is not evidence. QQQ itself shows
    nothing after any keynote (5 sessions: IS median -0.03%, hit 50%, n 20; OOS +2.03%, n 6).
- Variants tried: straddle sale against the two control weeks; drift at 1, 5 and 20 sessions, raw and minus QQQ, per host;
  10-day run-up into the keynote.
- Re-run 2026-12-26 after the evh.evret() fix (events dated before a ticker's history were silently priced from its first
  bars): only the QQQ-after-keynote rows changed (n 30 -> 26); verdict unchanged.

## Output

```
(a) keynote-week ATM straddle (close before the keynote), first expiry on/after it
       tk          d  dte   imp  real  ratio
0    AAPL 2020-09-15    4 0.046 0.074  1.599
1    AAPL 2021-09-14    4 0.025 0.023  0.942
2    AAPL 2022-09-07    3 0.029 0.018  0.626
3    AAPL 2023-09-12    4 0.025 0.024  0.971
4    AAPL 2024-09-09    7 0.038 0.008  0.202
5    AAPL 2025-09-09    4 0.023 0.016  0.698
6    NVDA 2020-05-14    2 0.043 0.091  2.146
7    NVDA 2021-04-12    7 0.040 0.105  2.625
8    NVDA 2022-03-22    4 0.060 0.036  0.593
9    NVDA 2023-03-21    4 0.055 0.034  0.617
10   NVDA 2024-03-18    7 0.091 0.073  0.809
11   NVDA 2025-03-18    4 0.059 0.015  0.258
12  GOOGL 2021-05-18    4 0.022 0.002  0.103
13  GOOGL 2022-05-11    3 0.038 0.014  0.376
14  GOOGL 2023-05-10    3 0.031 0.095  3.037
15  GOOGL 2024-05-14    4 0.033 0.041  1.257
16  GOOGL 2025-05-20    4 0.035 0.012  0.330
  keynote straddle seller P&L / spot (implied - realized)
    sell  IS <2024 : n  11 med  +0.14% p10  -6.35% p90  +2.40% mean  -0.93% hit 64%
    sell  OOS 2024+: n   6 med  +2.05% p10  -0.07% p90  +3.70% mean  +1.89% hit 83%
    sell  all      : n  17 med  +1.10% p10  -5.47% p90  +2.67% mean  +0.07% hit 71%
  control: same weekday 1 and 2 weeks earlier
    sell  IS <2024 : n  22 med  +0.35% p10  -4.68% p90  +2.96% mean  -0.95% hit 55%
    sell  OOS 2024+: n  12 med  -0.61% p10  -4.07% p90  +5.32% mean  -0.11% hit 50%
    sell  all      : n  34 med  +0.21% p10  -4.62% p90  +3.74% mean  -0.65% hit 53%
  median ratio realized/implied: keynote 0.70 (n 17), control 0.91 (n 34)

(b) drift from the keynote-day close
  host: keynote-day return (close before -> keynote close), not tradable after the fact
    day   IS <2024 : n  24 med  -0.27% p10  -1.86% p90  +3.84% mean  +0.59% hit 42%
    day   OOS 2024+: n   6 med  -0.72% p10  -2.48% p90  +0.71% mean  -0.83% hit 50%
    day   all      : n  30 med  -0.27% p10  -1.96% p90  +3.31% mean  +0.30% hit 43%
  host minus QQQ after the keynote close
    x1    IS <2024 : n  20 med  +0.15% p10  -1.49% p90  +4.03% mean  +0.91% hit 55%
    x1    OOS 2024+: n   6 med  +0.09% p10  -2.27% p90  +2.50% mean  +0.11% hit 50%
    x1    all      : n  26 med  +0.15% p10  -1.52% p90  +4.08% mean  +0.72% hit 54%
    x5    IS <2024 : n  20 med  +0.93% p10  -1.26% p90  +6.12% mean  +1.45% hit 65%
    x5    OOS 2024+: n   6 med  +1.38% p10  -3.21% p90  +5.55% mean  +1.24% hit 67%
    x5    all      : n  26 med  +0.93% p10  -1.27% p90  +5.92% mean  +1.40% hit 65%
    x20   IS <2024 : n  20 med  +0.52% p10  -4.22% p90  +5.28% mean  +1.23% hit 55%
    x20   OOS 2024+: n   6 med  +0.49% p10  -3.84% p90  +4.66% mean  +0.44% hit 67%
    x20   all      : n  26 med  +0.52% p10  -4.88% p90  +5.24% mean  +1.05% hit 58%
  host raw
    r5    IS <2024 : n  24 med  +1.71% p10  -2.67% p90  +7.33% mean  +1.91% hit 71%
    r5    OOS 2024+: n   6 med  +4.48% p10  -0.23% p90  +6.26% mean  +3.50% hit 83%
    r5    all      : n  30 med  +2.05% p10  -2.19% p90  +7.47% mean  +2.23% hit 73%
    r20   IS <2024 : n  24 med  +1.14% p10  -6.18% p90  +9.31% mean  +1.85% hit 62%
    r20   OOS 2024+: n   6 med  +2.36% p10  -1.99% p90  +7.57% mean  +2.65% hit 67%
    r20   all      : n  30 med  +1.14% p10  -6.14% p90  +9.33% mean  +2.01% hit 63%
  QQQ raw after any keynote close
    r1    IS <2024 : n  20 med  +0.33% p10  -1.37% p90  +1.07% mean  +0.11% hit 65%
    r1    OOS 2024+: n   6 med  +0.59% p10  -0.68% p90  +1.45% mean  +0.45% hit 83%
    r1    all      : n  26 med  +0.33% p10  -1.37% p90  +1.13% mean  +0.19% hit 69%
    r5    IS <2024 : n  20 med  -0.03% p10  -2.36% p90  +3.19% mean  +0.27% hit 50%
    r5    OOS 2024+: n   6 med  +2.03% p10  +0.70% p90  +4.06% mean  +2.26% hit 83%
    r5    all      : n  26 med  +0.54% p10  -2.02% p90  +3.66% mean  +0.73% hit 58%
    r20   IS <2024 : n  20 med  +1.60% p10  -5.42% p90  +5.94% mean  +0.75% hit 55%
    r20   OOS 2024+: n   6 med  +2.91% p10  -2.47% p90  +6.21% mean  +2.21% hit 67%
    r20   all      : n  26 med  +1.96% p10  -5.11% p90  +6.21% mean  +1.09% hit 58%
  host run-up into the keynote (10 sessions, raw)
    run   IS <2024 : n  24 med  +1.34% p10  -4.44% p90  +9.65% mean  +2.67% hit 62%
    run   OOS 2024+: n   6 med  +3.12% p10  -0.12% p90  +5.78% mean  +2.93% hit 83%
    run   all      : n  30 med  +1.73% p10  -3.71% p90  +9.02% mean  +2.72% hit 67%
  AAPL x20 (host - QQQ, 20 sessions): n   9 med  +0.37% p10  -4.37% p90  +5.51% mean  +0.80% hit 56%
  NVDA x20 (host - QQQ, 20 sessions): n   9 med  +0.69% p10  -5.85% p90  +9.76% mean  +2.43% hit 67%
  GOOGL x20 (host - QQQ, 20 sessions): n   8 med  +0.17% p10  -3.17% p90  +2.92% mean  -0.21% hit 50%

  control for (b): host minus QQQ over every 5-session window of the same years (unconditional drift)
    AAPL: all windows med +0.17% hit 54% (n 2270) | after keynote med -0.74% hit 33% (n 9)
    NVDA: all windows med +0.57% hit 56% (n 2270) | after keynote med +2.99% hit 89% (n 9)
    GOOGL: all windows med +0.14% hit 53% (n 2017) | after keynote med +1.25% hit 75% (n 8)
```
