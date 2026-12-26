# Idea 72: dividend initiations

**Verdict: REFUTED.** A stock's first regular dividend (initiation) does not give a usable drift after the ex-date close.

- 41 clean initiations from 2012 onward. Names that paid before under another ticker or entity, REITs with truncated files, and names whose adjusted/close factor shows dividends in the 3 years before were all dropped (27 dropped).
- The drift against 10 non-initiators matched on 60-day momentum flips sign between halves:
  - 20 sessions: IS median +0.49% (hit 59%, n 32) vs OOS 2024+ -4.05% (hit 33%, n 9).
  - 60 sessions: IS +1.29% (hit 53%) vs OOS -8.56% (hit 25%, n 8).
- Raw 60-session returns: IS +5.04% vs OOS -6.24%. The IS mean (+5.5% abnormal) comes from the p90 tail (+25%), not from the typical event.
- Minus SPY, 20 sessions: IS median +0.01%, OOS -0.89%.
- 5-session minus SPY is +0.64% median (hit 63%, n 27). That is too small and too rare to trade (2-6 events a year).
- Caveats: there are no declaration dates, so entry is at the ex-date (the announcement return is missed). Some ticker-change contamination may remain.
- Variants tried: 3 (raw, minus SPY, momentum-matched). No gate was tried, because the plain version is clearly negative OOS.

## Output

```
tickers with dividends: 1039 of 1438; earliest ex-date by year: 2003:135 2004:213 2005:17 2006:21 2007:113 2008:34 2009:23 2010:26 2011:42 2012:38 2013:23 2014:20 2015:20 2016:7 2017:21 2018:21 2019:25 2020:14 2021:17 2022:23 2023:39 2024:50 2025:66 2026:31
dropped (adj/close factor shows dividends, or no bars, in the 3 years before): 27: CRH* LIN* BITA GOOGL BAM* GILD BX* KKR* CIVI VG TMH WBA* PEAK* RPRX KIM* MRVL* ETH GOOG PSA* LB BKR* WELL* MDLZ* FB ALK SHEL* AON*
initiation events (first ex-date 2012+, bars 3y before, 2nd payment within 120d): 41
  by year: 2012:8 2013:3 2014:3 2017:1 2018:1 2019:2 2020:3 2021:6 2022:2 2023:3 2024:3 2025:4 2026:2
events with control: 41
  initiators: raw return from the ex-date close
    r20   IS <2024 : n  32 med  +1.74% p10  -9.68% p90 +11.48% mean  +1.66% hit 59%
    r20   OOS 2024+: n   9 med  -1.11% p10 -12.40% p90  +9.46% mean  -1.61% hit 44%
    r20   all      : n  41 med  +0.88% p10 -10.03% p90 +11.64% mean  +0.94% hit 56%
    r60   IS <2024 : n  32 med  +5.04% p10 -19.17% p90 +29.32% mean  +4.83% hit 56%
    r60   OOS 2024+: n   8 med  -6.24% p10 -23.75% p90  +6.03% mean  -8.04% hit 38%
    r60   all      : n  40 med  +1.80% p10 -20.73% p90 +26.14% mean  +2.26% hit 52%
  initiators minus SPY
    x5    IS <2024 : n  18 med  +0.69% p10  -3.67% p90  +5.48% mean  +0.90% hit 61%
    x5    OOS 2024+: n   9 med  +0.29% p10  -4.14% p90  +3.59% mean  -0.13% hit 67%
    x5    all      : n  27 med  +0.64% p10  -3.95% p90  +4.89% mean  +0.56% hit 63%
    x20   IS <2024 : n  18 med  +0.01% p10  -8.02% p90 +10.56% mean  +1.77% hit 50%
    x20   OOS 2024+: n   9 med  -0.89% p10  -9.77% p90  +4.76% mean  -1.84% hit 44%
    x20   all      : n  27 med  -0.06% p10  -8.13% p90 +10.20% mean  +0.56% hit 48%
    x60   IS <2024 : n  18 med  -0.30% p10 -15.04% p90 +27.80% mean  +5.36% hit 50%
    x60   OOS 2024+: n   8 med  -9.04% p10 -27.27% p90  +1.90% mean -11.14% hit 25%
    x60   all      : n  26 med  -2.22% p10 -24.83% p90 +22.32% mean  +0.28% hit 42%
  initiators minus 10 momentum-matched non-initiators (median)
    a1    IS <2024 : n  32 med  +0.34% p10  -1.78% p90  +2.53% mean  +0.88% hit 53%
    a1    OOS 2024+: n   9 med  -0.86% p10  -2.89% p90  +1.54% mean  -0.69% hit 44%
    a1    all      : n  41 med  +0.05% p10  -2.35% p90  +2.52% mean  +0.54% hit 51%
    a5    IS <2024 : n  32 med  +0.34% p10  -5.29% p90  +5.42% mean  +0.33% hit 59%
    a5    OOS 2024+: n   9 med  +1.67% p10  -4.58% p90  +3.65% mean  +0.05% hit 67%
    a5    all      : n  41 med  +0.37% p10  -5.40% p90  +4.87% mean  +0.27% hit 61%
    a20   IS <2024 : n  32 med  +0.49% p10  -7.42% p90  +8.42% mean  +1.16% hit 59%
    a20   OOS 2024+: n   9 med  -4.05% p10  -9.44% p90  +5.72% mean  -2.08% hit 33%
    a20   all      : n  41 med  +0.06% p10  -8.29% p90  +8.45% mean  +0.45% hit 54%
    a60   IS <2024 : n  32 med  +1.29% p10 -10.18% p90 +25.26% mean  +5.49% hit 53%
    a60   OOS 2024+: n   8 med  -8.56% p10 -17.57% p90  +6.96% mean  -6.45% hit 25%
    a60   all      : n  40 med  -0.25% p10 -17.55% p90 +23.38% mean  +3.11% hit 48%
events: CRM:2024-03 AAL:2014-07 AAPL:2012-08 PYPL:2025-11 NVDA:2012-11 URI:2023-02 LRCX:2014-06 TMO:2012-03 RNG:2026-03 DAL:2013-08 LNG:2021-11 META:2024-02 WDC:2012-09 SATS:2026-11 ICE:2013-12 BKNG:2024-03 MU:2021-09 NDAQ:2012-06 MTDR:2021-03 WLL:2022-02 INFO:2020-02 EBAY:2019-02 LVS:2012-03 EA:2020-12 CIT:2013-11 REGN:2025-02 YY:2020-09 JNPR:2014-08 CTSH:2017-05 ZBH:2012-03 LH:2022-05 AG:2021-05 GME:2012-02 UI:2019-08 SSRM:2021-03 PAGS:2025-05 TMUS:2023-11 VTRS:2021-05 NXPI:2018-09 PAYC:2023-05 MTCH:2025-01
```
