# Idea 77: China Golden Week

**Verdict: REFUTED.** US-listed China funds around Golden Week (mainland closed about Oct 1-7) show no stable pattern. There are only about 9 independent years: the tickers move together, and the cached FXI, MCHI, KWEB and ASHR bars only reach back to 2017.

Window used: three sessions before Oct 1 through four sessions after the mainland reopens (the same shape as the Lunar New Year lead).
- FXI per year: 6 of 9 up (-6.4% in 2018, -8.9% in 2022, -3.1% in 2025). KWEB: 5 of 9 up.
- Pooled, minus SPY: IS median +0.79% (hit 55%) vs OOS +1.78% (hit 50%).
- Pooled control (same-length windows from the same year, outside Sep 15 - Oct 31): IS -0.08%, OOS +1.25%.

While the mainland is shut (last US session before Oct 1 to the session before reopening):
- Pooled IS median +1.16% (hit 72%, n 50 ticker-years).
- That is weak and correlated across tickers. FXI's own 2012-19 sample is n 3.

OOS (2024-25) is one event: the September 2024 stimulus rally (pre-window +4.8%, closure +5.3%), followed by an 8.5% median reversal after reopening (hit 0%). It is not a seasonal effect.

The earlier mainland-index scan (china_calendar_scan.md) also found no National Day edge. Variants tried: 4 sub-windows x raw / minus SPY. No gate.

## Output

```

FXI (2017-2025): full window per year 17:+5.7% 18:-6.4% 19:+2.4% 20:+7.6% 21:+3.9% 22:-8.9% 23:+0.5% 24:+10.8% 25:-3.1%
  2012-19: pre med -0.05% hit 33% | hol med +0.40% hit 67% | post med +0.89% hit 67% | full med +2.41% hit 67% | xfull med +2.98% hit 67% | ctl med +1.03% hit 67%  n 3
  2020-23: pre med +0.52% hit 75% | hol med +1.81% hit 75% | post med +1.41% hit 75% | full med +2.21% hit 75% | xfull med +0.45% hit 50% | ctl med -1.80% hit 0%  n 4
  2024-25: pre med +4.33% hit 100% | hol med +7.47% hit 50% | post med -7.25% hit 0% | full med +3.82% hit 50% | xfull med +2.25% hit 50% | ctl med +1.69% hit 100%  n 2

MCHI (2017-2025): full window per year 17:+6.2% 18:-8.1% 19:+1.1% 20:+8.4% 21:+3.2% 22:-8.4% 23:+0.6% 24:+11.9% 25:-3.4%
  2012-19: pre med -0.03% hit 33% | hol med +0.36% hit 67% | post med +0.81% hit 67% | full med +1.08% hit 67% | xfull med +1.65% hit 67% | ctl med +1.92% hit 67%  n 3
  2020-23: pre med +0.43% hit 50% | hol med +1.46% hit 75% | post med +0.82% hit 75% | full med +1.88% hit 75% | xfull med +0.91% hit 50% | ctl med -2.23% hit 25%  n 4
  2024-25: pre med +6.08% hit 100% | hol med +8.57% hit 50% | post med -9.23% hit 0% | full med +4.28% hit 50% | xfull med +2.71% hit 50% | ctl med +1.42% hit 100%  n 2

KWEB (2017-2025): full window per year 17:+5.5% 18:-9.6% 19:-0.1% 20:+8.5% 21:+4.2% 22:-14.3% 23:+1.3% 24:+16.3% 25:-6.1%
  2012-19: pre med -0.14% hit 33% | hol med +1.21% hit 67% | post med +1.66% hit 67% | full med -0.14% hit 33% | xfull med +0.42% hit 67% | ctl med +0.91% hit 67%  n 3
  2020-23: pre med -0.01% hit 50% | hol med +2.14% hit 100% | post med +0.31% hit 50% | full med +2.72% hit 75% | xfull med +1.29% hit 50% | ctl med -1.33% hit 50%  n 4
  2024-25: pre med +8.51% hit 100% | hol med +7.26% hit 100% | post med -9.73% hit 0% | full med +5.13% hit 50% | xfull med +3.56% hit 50% | ctl med +1.33% hit 100%  n 2

ASHR (2017-2025): full window per year 17:+4.6% 18:-6.4% 19:+2.2% 20:+6.8% 21:+0.9% 22:-2.1% 23:-1.2% 24:+13.6% 25:-0.8%
  2012-19: pre med +0.52% hit 67% | hol med -0.15% hit 33% | post med +1.44% hit 67% | full med +2.17% hit 67% | xfull med +2.29% hit 67% | ctl med +1.22% hit 67%  n 3
  2020-23: pre med +0.18% hit 50% | hol med +0.75% hit 50% | post med +0.15% hit 50% | full med -0.19% hit 50% | xfull med +0.20% hit 50% | ctl med -0.92% hit 25%  n 4
  2024-25: pre med +8.94% hit 100% | hol med +11.74% hit 50% | post med -11.56% hit 0% | full med +6.40% hit 50% | xfull med +4.83% hit 50% | ctl med +0.33% hit 50%  n 2

BABA (2014-2025): full window per year 14:-4.5% 15:+15.7% 16:-5.9% 17:+6.8% 18:-10.3% 19:-3.1% 20:+11.0% 21:+11.1% 22:-6.2% 23:-2.2% 24:+12.9% 25:-7.2%
  2012-19: pre med -0.27% hit 33% | hol med +0.43% hit 67% | post med -1.76% hit 33% | full med -3.79% hit 33% | xfull med -2.55% hit 17% | ctl med +0.80% hit 50%  n 6
  2020-23: pre med +1.84% hit 75% | hol med +1.21% hit 75% | post med -0.42% hit 50% | full med +4.42% hit 50% | xfull med +0.84% hit 50% | ctl med -2.38% hit 25%  n 4
  2024-25: pre med +6.51% hit 100% | hol med +6.10% hit 100% | post med -9.22% hit 0% | full med +2.88% hit 50% | xfull med +1.31% hit 50% | ctl med +1.19% hit 100%  n 2

EWH (2012-2025): full window per year 12:+1.0% 13:+2.4% 14:+0.1% 15:+4.5% 16:-1.6% 17:+3.1% 18:-7.2% 19:+0.2% 20:+2.4% 21:+1.4% 22:-5.9% 23:+2.2% 24:+6.4% 25:+0.3%
  2012-19: pre med -0.39% hit 38% | hol med +0.97% hit 75% | post med +0.34% hit 62% | full med +0.61% hit 75% | xfull med +0.78% hit 25% | ctl med +0.64% hit 88%  n 8
  2020-23: pre med +0.83% hit 75% | hol med +1.81% hit 100% | post med -0.73% hit 0% | full med +1.79% hit 75% | xfull med -1.29% hit 50% | ctl med -0.50% hit 25%  n 4
  2024-25: pre med +4.75% hit 100% | hol med +4.20% hit 50% | post med -5.17% hit 0% | full med +3.35% hit 100% | xfull med +1.78% hit 50% | ctl med +1.04% hit 100%  n 2
  all tickers pooled (2024+ = OOS)
    pre   IS <2024 : n  50 med  +0.05% p10  -2.46% p90  +2.63% mean  +0.10% hit 50%
    pre   OOS 2024+: n  12 med  +4.75% p10  +1.21% p90 +15.63% mean  +6.52% hit 100%
    pre   all      : n  62 med  +0.71% p10  -2.42% p90  +6.54% mean  +1.34% hit 60%
    hol   IS <2024 : n  50 med  +1.16% p10  -3.32% p90  +3.78% mean  +0.89% hit 72%
    hol   OOS 2024+: n  12 med  +5.26% p10  -0.51% p90 +17.03% mean  +7.56% hit 67%
    hol   all      : n  62 med  +1.24% p10  -1.31% p90  +8.69% mean  +2.18% hit 71%
    post  IS <2024 : n  50 med  +0.34% p10  -4.84% p90  +2.38% mean  -0.58% hit 54%
    post  OOS 2024+: n  12 med  -8.48% p10 -13.44% p90  -2.21% mean  -8.69% hit 0%
    post  all      : n  62 med  -0.97% p10  -9.98% p90  +2.31% mean  -2.15% hit 44%
    full  IS <2024 : n  50 med  +1.04% p10  -8.11% p90  +7.65% mean  +0.45% hit 62%
    full  OOS 2024+: n  12 med  +3.35% p10  -5.80% p90 +13.54% mean  +4.31% hit 58%
    full  all      : n  62 med  +1.04% p10  -7.18% p90 +11.02% mean  +1.20% hit 61%
    xfull IS <2024 : n  42 med  +0.79% p10  -4.63% p90  +3.94% mean  -0.06% hit 55%
    xfull OOS 2024+: n  12 med  +1.78% p10  -6.43% p90 +11.03% mean  +2.74% hit 50%
    xfull all      : n  54 med  +0.79% p10  -5.06% p90  +7.34% mean  +0.56% hit 54%
    ctl   IS <2024 : n  50 med  -0.08% p10  -3.03% p90  +2.04% mean  -0.34% hit 48%
    ctl   OOS 2024+: n  12 med  +1.25% p10  +0.17% p90  +2.48% mean  +1.17% hit 92%
    ctl   all      : n  62 med  +0.26% p10  -2.75% p90  +2.22% mean  -0.05% hit 56%
```
