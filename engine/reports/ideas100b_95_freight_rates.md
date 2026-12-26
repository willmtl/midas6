# Idea 95: container freight rate spikes (free proxies)

**Verdict: REFUTED.** Idea 95: container freight rate spikes as a signal to avoid retailers (XRT) and buy shippers.

- Drewry WCI and Freightos FBX history are not free. Two free proxies were used, with one event per 60 sessions:
  - (a) FRED PCU483111483111, the PPI for deep sea freight. Lagged 45 days. Spike = 3-month change above the 2006-19 top-quintile cut (+3.4%). 33 events, 2005-2026.
  - (b) BDRY, the dry bulk freight ETF. 20-session return above its expanding 90th percentile. 13 events, 2019+.
- ETF history: EODHD daily from 2005 (engine/.cache/eod_daily, fetched for this pass).
- XRT minus SPY over the next 20 sessions, median after a spike vs the all-days control:
  - Proxy (a): before 2020 -0.29% (hit 47%, n 15) vs +0.02%; 2020-23 -0.02% vs -0.31%; 2024+ +0.85% (hit 71%, n 7) vs -0.79%.
  - Proxy (b): 2020-23 +6.54% (n 9); 2024+ -1.62% (n 3).
  - No consistent underperformance by retailers after freight spikes. The "avoid XRT" leg fails.
- Shippers, minus SPY over 20 sessions:
  - MATX: before 2020 -1.81% (hit 38%, n 16); 2020-23 +4.73%; 2024+ +2.70% (p10 -10%).
  - ZIM (from 2021): proxy (a) 2020-23 +7.1% (n 8), 2024+ -0.1% (n 7, hit 43%, p90 +38%). Proxy (b) 2020-23 +19% (n 6), 2024+ +7.4% (n 3, p10 -18%).
  - The shipper gains exist only in the 2020-22 shipping boom, and the tails are huge. Before 2020 the sign is negative.
- Variants tried: 2 proxies, no gates.
- Fix made while running this: evh.evret() now skips events dated before a ticker's history starts. Before the fix it priced them from the first bars of the history. Ideas 69 and 72 re-ran with identical output. Idea 70 changed only in its QQQ-after-keynote rows, and its verdict holds.

## Output

```
PPI deep sea freight 3m change: top-quintile cut (2006-19) +3.36%; months above: 115 of 462

== a. PPI deep sea freight 3m change top quintile: 33 events: 2005-01-03, 2008-07-15, 2008-10-15, 2009-12-15, 2010-03-17, 2010-06-14, 2010-09-14, 2011-05-16, 2012-05-15, 2014-03-17, 2015-06-15, 2016-12-15, 2017-04-17, 2018-03-19, 2018-07-16, 2018-10-15, 2020-01-14, 2021-04-14, 2021-07-15, 2021-10-15, 2022-01-14, 2022-04-14, 2022-07-15, 2022-10-17, 2023-09-14, 2024-04-15, 2024-08-14, 2025-03-17, 2025-12-15, 2026-03-17, 2026-06-15, 2026-09-14, 2026-12-15
    XRT -SPY 20d <2020   : n  15 med  -0.29% p10  -5.95% p90  +4.18% mean  -0.62% hit 47%
    XRT -SPY 20d 2020-23 : n   9 med  -0.02% p10  -3.40% p90  +7.01% mean  +0.44% hit 44%
    XRT -SPY 20d 2024+   : n   7 med  +0.85% p10  -3.26% p90  +2.84% mean  +0.27% hit 71%
    ZIM -SPY 20d <2020   : n 0
    ZIM -SPY 20d 2020-23 : n   8 med  +7.08% p10  -4.85% p90 +25.55% mean  +8.28% hit 75%
    ZIM -SPY 20d 2024+   : n   7 med  -0.10% p10  -2.47% p90 +38.23% mean +12.27% hit 43%
    MATX-SPY 20d <2020   : n  16 med  -1.81% p10  -6.00% p90  +5.78% mean  -1.64% hit 38%
    MATX-SPY 20d 2020-23 : n   9 med  +4.73% p10 -10.80% p90 +10.08% mean  +1.69% hit 67%
    MATX-SPY 20d 2024+   : n   7 med  +2.70% p10 -10.10% p90  +6.82% mean  -0.55% hit 57%
    SPY      20d <2020   : n  16 med  +0.48% p10  -2.15% p90  +4.22% mean  +0.81% hit 56%
    SPY      20d 2020-23 : n   9 med  +2.38% p10  -6.07% p90  +8.35% mean  +1.14% hit 56%
    SPY      20d 2024+   : n   7 med  +2.52% p10  -1.71% p90  +3.81% mean  +1.51% hit 86%
    control XRT-SPY 20d all days <2020: n 3397 med  +0.02% p10  -4.61% p90  +4.40% mean  +0.03% hit 50%
    control XRT-SPY 20d all days 2020-23: n 1006 med  -0.31% p10  -5.92% p90  +7.82% mean  +0.41% hit 47%
    control XRT-SPY 20d all days 2024+: n 729 med  -0.79% p10  -5.85% p90  +5.15% mean  -0.48% hit 43%

== b. BDRY 20-session return above its expanding 90th percentile (known at the close): 13 events: 2019-07-30, 2020-04-14, 2020-07-09, 2020-12-31, 2021-04-27, 2021-10-04, 2022-09-27, 2022-12-21, 2023-03-21, 2023-11-24, 2024-02-27, 2025-07-17, 2026-01-27
    XRT -SPY 20d <2020   : n   1 med  -5.06% p10  -5.06% p90  -5.06% mean  -5.06% hit 0%
    XRT -SPY 20d 2020-23 : n   9 med  +6.54% p10  -2.77% p90 +12.73% mean  +5.92% hit 67%
    XRT -SPY 20d 2024+   : n   3 med  -1.62% p10  -2.08% p90  +1.82% mean  -0.38% hit 33%
    ZIM -SPY 20d <2020   : n 0
    ZIM -SPY 20d 2020-23 : n   6 med +18.99% p10  -2.94% p90 +43.58% mean +19.88% hit 83%
    ZIM -SPY 20d 2024+   : n   3 med  +7.44% p10 -18.25% p90 +24.57% mean  +3.87% hit 67%
    MATX-SPY 20d <2020   : n   1 med -12.78% p10 -12.78% p90 -12.78% mean -12.78% hit 0%
    MATX-SPY 20d 2020-23 : n   9 med  -2.64% p10  -8.45% p90 +16.46% mean  +3.72% hit 44%
    MATX-SPY 20d 2024+   : n   3 med  -6.21% p10  -8.15% p90  +4.82% mean  -2.42% hit 33%
    SPY      20d <2020   : n   1 med  -4.61% p10  -4.61% p90  -4.61% mean  -4.61% hit 0%
    SPY      20d 2020-23 : n   9 med  +3.82% p10  +0.54% p90  +6.54% mean  +3.71% hit 100%
    SPY      20d 2024+   : n   3 med  +2.66% p10  +0.26% p90  +2.69% mean  +1.67% hit 67%
```
