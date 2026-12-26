# New idea 69: Dow Jones Industrial Average additions and deletions (2026-12-26)

Script: `engine/experiments/ideas100b/n69_dow.py`. Data: `engine/.cache/dow` (Wikipedia change list), cached daily bars. Announcement
dates are a hand list of S&P Dow Jones Indices press dates (after the close), so entry is the close of the next session. The
mechanical changes (2019 DowDuPont spin-off, 2020 UTX->RTX merger) are left out. For 2026-06-29 the press date is not on
file, so entry is the effective date minus 5 sessions. Returns are minus DIA (the Dow ETF) over the same window. The sample
is 11 announcements, 21 added and 19 deleted names, 2004-2026. Old tickers without bars are dropped (IP, GM).

## Verdict: REFUTED

There is no post-announcement drift that a buy-only rule could use.

- **Added names** (DIA-adjusted). At 20 sessions: IS median +2.2%, p10 -4.3%, p90 +8.6%, hit 59% (n 17); OOS 2024+
  median -1.6%, hit 25% (n 4). At 60 sessions: IS +1.7%, hit 59%; OOS -6.2%, hit 25%. The IS mean is carried by one name,
  CRM in 2020 (+27.7% in 5 days). The 2024 additions, NVDA and SHW, lost 9-19% against DIA over 60 days.
- **Deleted names, bought as a rebound.** At 5 sessions: IS median -1.9%, hit 33%. At 20 sessions: OOS median -6.4%, hit
  0% (n 4). At 60 sessions: OOS -19.7%. The deleted names kept falling (WBA, INTC, DOW), so the buy-only rebound leg loses.
- **Only window with an edge.** Holding the added name from the first tradable close to the effective date (2-9 sessions)
  made a median +1.05% against DIA, p10 -0.85%, p90 +4.65%, hit 71% (IS +1.05% n 17, OOS +1.34% n 4). This is the known
  index-inclusion run-up. It comes from about one announcement every two years, so it cannot be a sleeve in the main
  strategy. Variants tried: 1, 5, 20 and 60-session drift for both legs, plus the entry-to-effective window.

## Output

```
  no bars before event: del IP 2004-04-01
  no bars before event: del GM 2009-06-01
    leg     tk          d         t0     r5     x5    x20    x60
0   add     VZ 2004-04-01 2004-04-02  +0.9%  +0.6%  +2.8%  -2.5%
1   add    AIG 2004-04-01 2004-04-02  +3.3%  +3.0%  -1.7%  -3.8%
2   del     EK 2004-04-01 2004-04-02  +1.1%  +0.7%  +5.4%  +7.5%
3   add    PFE 2004-04-01 2004-04-02  -0.9%  -1.3%  +2.2%  -4.5%
4   del      T 2004-04-01 2004-04-02  -1.6%  -1.9%  +3.0%  -2.2%
5   add    CVX 2008-02-11 2008-02-12  +6.4%  +6.2%  +8.8% +16.5%
6   del    HON 2008-02-11 2008-02-12  -2.1%  -2.3%  +1.0%  -0.4%
7   add    BAC 2008-02-11 2008-02-12  +0.4%  +0.1% -11.6% -16.4%
8   del     MO 2008-02-11 2008-02-12  +0.7%  +0.4%  +3.6%  -7.1%
9   add    KFT 2008-09-18 2008-09-19  -5.8%  -3.7%  +4.8%  +0.8%
10  del    AIG 2008-09-18 2008-09-19 -18.2% -16.1% -22.5% -30.5%
11  add   CSCO 2009-06-01 2009-06-02  +2.4%  +2.1%  -1.6%  +2.7%
12  add    TRV 2009-06-01 2009-06-02  +2.5%  +2.2%  -1.3%  +4.4%
13  del      C 2009-06-01 2009-06-02  -2.8%  -3.1% -12.1% +22.8%
14  add    UNH 2012-09-14 2012-09-17  +2.8%  +2.9%  +6.6%  +2.6%
15  del    KFT 2012-09-14 2012-09-17  +4.9%  +5.0%    NaN    NaN
16  add      V 2013-09-10 2013-09-11  +3.9%  +1.6%  +2.2%  +5.0%
17  del    HPQ 2013-09-10 2013-09-11  -2.1%  -4.4%  +5.0% +19.1%
18  add     GS 2013-09-10 2013-09-11  +1.8%  -0.5%  -2.9%  -2.9%
19  del    BAC 2013-09-10 2013-09-11  +0.4%  -1.9%  -2.0%  +2.1%
20  add    NKE 2013-09-10 2013-09-11  +2.8%  +0.5%  +8.4% +13.6%
21  del     AA 2013-09-10 2013-09-11  +4.4%  +2.1%  +2.4% +10.9%
22  add   AAPL 2015-03-06 2015-03-09  -1.7%  -1.7%  -0.1%  +1.7%
23  del      T 2015-03-06 2015-03-09  -0.9%  -0.9%  +0.2%  +4.4%
24  add    WBA 2018-06-19 2018-06-20  -2.6%  -0.4%  -6.3%  -2.9%
25  del     GE 2018-06-19 2018-06-20  +8.4% +10.6%  +4.8%  -7.8%
26  add    CRM 2020-08-24 2020-08-25 +30.2% +28.7% +14.6% +14.7%
27  del    RTX 2020-08-24 2020-08-25  -0.4%  -1.9%  +1.0%  +9.7%
28  add    HON 2020-08-24 2020-08-25  +2.1%  +0.6%  +1.8% +17.9%
29  del    PFE 2020-08-24 2020-08-25  -4.0%  -5.5%  -1.0%  -9.7%
30  add   AMGN 2020-08-24 2020-08-25  +1.1%  -0.4%  +3.1% -12.5%
31  del    XOM 2020-08-24 2020-08-25  -3.5%  -5.0% -10.6% -13.3%
32  add   AMZN 2024-02-20 2024-02-21  +2.7%  +1.8%  +3.4%  +5.5%
33  del    WBA 2024-02-20 2024-02-21  -2.7%  -3.6%  -5.4% -19.1%
34  add    SHW 2024-11-01 2024-11-04  +4.0%  -2.0%  -1.6% -10.7%
35  del   INTC 2024-11-01 2024-11-04 +11.2%  +5.3%  -7.4% -20.2%
36  add   NVDA 2024-11-01 2024-11-04  +6.8%  +0.8%  -4.0% -20.5%
37  del    DOW 2024-11-01 2024-11-04  -3.5%  -9.5% -15.6% -28.3%
38  add  GOOGL 2026-06-22 2026-06-22  +1.1%  +0.2%  -1.6%  -1.6%
39  del     VZ 2026-06-22 2026-06-22  -2.8%  -3.7%  -4.3% +10.1%
  add: raw and DIA-adjusted return from the close after the announcement
    r1    IS <2024 : n  17 med  +0.47% p10  -1.59% p90  +1.65% mean  +1.41% hit 59%
    r1    OOS 2024+: n   4 med  +1.93% p10  -0.41% p90  +3.34% mean  +1.60% hit 75%
    r1    all      : n  21 med  +0.72% p10  -1.27% p90  +2.84% mean  +1.45% hit 62%
    x5    IS <2024 : n  17 med  +0.55% p10  -1.43% p90  +4.27% mean  +2.38% hit 65%
    x5    OOS 2024+: n   4 med  +0.52% p10  -1.33% p90  +1.49% mean  +0.21% hit 75%
    x5    all      : n  21 med  +0.55% p10  -1.71% p90  +2.99% mean  +1.97% hit 67%
    x20   IS <2024 : n  17 med  +2.19% p10  -4.27% p90  +8.57% mean  +1.75% hit 59%
    x20   OOS 2024+: n   4 med  -1.57% p10  -3.30% p90  +1.88% mean  -0.95% hit 25%
    x20   all      : n  21 med  +1.83% p10  -4.04% p90  +8.39% mean  +1.23% hit 52%
    x60   IS <2024 : n  17 med  +1.74% p10  -7.69% p90 +15.44% mean  +2.02% hit 59%
    x60   OOS 2024+: n   4 med  -6.17% p10 -17.59% p90  +3.38% mean  -6.84% hit 25%
    x60   all      : n  21 med  +0.75% p10 -12.54% p90 +14.73% mean  +0.34% hit 52%
  del: raw and DIA-adjusted return from the close after the announcement
    r1    IS <2024 : n  15 med  -0.37% p10  -1.96% p90  +2.11% mean  +1.13% hit 40%
    r1    OOS 2024+: n   4 med  +1.46% p10  -0.61% p90  +3.39% mean  +1.41% hit 50%
    r1    all      : n  19 med  -0.30% p10  -1.79% p90  +3.13% mean  +1.19% hit 42%
    x5    IS <2024 : n  15 med  -1.92% p10  -5.28% p90  +3.84% mean  -1.61% hit 33%
    x5    OOS 2024+: n   4 med  -3.65% p10  -7.73% p90  +2.60% mean  -2.88% hit 25%
    x5    all      : n  19 med  -1.94% p10  -6.26% p90  +5.07% mean  -1.88% hit 32%
    x20   IS <2024 : n  14 med  +0.99% p10 -11.66% p90  +4.94% mean  -1.56% hit 64%
    x20   OOS 2024+: n   4 med  -6.36% p10 -13.16% p90  -4.64% mean  -8.17% hit 0%
    x20   all      : n  18 med  -0.38% p10 -13.19% p90  +4.89% mean  -3.03% hit 50%
    x60   IS <2024 : n  14 med  +0.82% p10 -12.21% p90 +16.66% mean  +0.40% hit 50%
    x60   OOS 2024+: n   4 med -19.65% p10 -25.89% p90  +1.32% mean -14.39% hit 25%
    x60   all      : n  18 med  -1.30% p10 -22.65% p90 +13.38% mean  -2.89% hit 44%

  check: DIA-adjusted return of added names from the first close after the announcement (tradable) to the effective-date close
  add, entry -> effective date
    x     IS <2024 : n  17 med  +1.05% p10  -0.68% p90  +4.77% mean  +2.55% hit 71%
    x     OOS 2024+: n   4 med  +1.34% p10  -1.33% p90  +2.99% mean  +0.98% hit 75%
    x     all      : n  21 med  +1.05% p10  -0.85% p90  +4.65% mean  +2.25% hit 71%
```
