# New idea 2: intraday implied-volatility spike entry for the weekly put (2026-12-26)

**Verdict: REFUTED as an IV-spike rule; side finding LEAD: a fixed 11:00 Friday entry.** The spike entry adds a little,
but not in both halves at any threshold, and a plain 11:00 entry with no IV trigger beats it by more.
- Base, 0.20-delta put at 15:50 (5m chain, 332 Fridays): 9.30% CAGR / 1.52 Sharpe / -9.15% DD, IS 2.83, OOS 0.54,
  -top5 1.38. (chain_1550 on the same Fridays: 9.07 / 1.49, so the 5m data matches.)
- Spike entry 1.10x the 10:00 ATM IV (16% of Fridays, median entry 11:25): 9.66% / 1.55, IS 2.78 (lower), OOS 0.58,
  -top5 1.40. 1.05x: 10.03% / 1.63, IS 3.18 but OOS 0.54 (equal; OOS P&L gain -0.04%). 1.15x: 9.45% / 1.54, IS 2.73
  (lower), OOS 0.61. On spike days the credit is higher than at 15:50 (median +3 to +4 bp, better 72-79% of the time),
  but that is mostly the extra hours of time value from selling earlier, not the IV spike.
- Control, sell at 11:00 every Friday: 11.79% / 1.93 / -9.53% DD, IS 3.77, OOS 0.63, -top5 1.79, worst week -7.01 vs
  -6.72. Non-spike days: 11:00 credit +3.1 bp median over 15:50, P&L sum +18-21%. On spike days the 11:00 entry loses to
  15:50 (sum -4 to -7%), which is what the spike rule partly avoids.
- Why the 11:00 entry is only a LEAD: 2020 (from March) carries much of IS (Sharpe 11.9); OOS edge is small (0.63 vs
  0.54); bid/ask at 11:00 may differ from what the live wheel gets (it trades 15:30-16:00); needs a check against the
  whole 1750-day 15:50 history (5m chain only has these Friday files) and a paper test before any change.

Method: `engine/experiments/ideas100b/n02_ivspike.py`; chain5m/QQQ Friday files with a 5-9 DTE expiry (2020-03..2026-12),
spot = open of the matching bars5m bar, Black-Scholes IV/delta per strike per bar, ATM = strike nearest spot; 5-minute
granularity (chain1m only covers 15:25-16:00 and 0DTE); bid fills, cash-secured, settled at intrinsic on the 16:00
expiry close.

```
Friday 5m files with a 5-9 DTE expiry: 340 (2020-03-06 .. 2026-12-11)
Fridays usable: 332
base: 0.20d put at 15:50 (5m chain)            CAGR   9.30 Shrp  1.52 DD   -9.15 | IS  2.83 OOS  0.54 | -top5wk  1.38 | worst wk  -6.72 | yrs 2020:8.5 2021:1.7 2022:1.5 2023:4.0 2024:0.5 2025:0.9 2026:0.2
spike entry, ATM IV >= 1.05x 10:00 level       CAGR  10.03 Shrp  1.63 DD   -8.44 | IS  3.18 OOS  0.54 | -top5wk  1.48 | worst wk  -7.41 | yrs 2020:8.3 2021:2.3 2022:1.9 2023:3.1 2024:0.6 2025:0.6 2026:0.4 | spike days 98 (30%)
    spike days: credit vs 15:50 median   +3.7 bp (spike better 79%) | P&L vs 15:50 median   +4.1 bp p10   -13.7 p90   +19.2 sum  +4.26% | IS sum  +4.30% OOS sum  -0.04% | spot at entry vs 15:50 median +0.04%
    spike-day P&L: spike entry worst  -7.41% p10  -0.54% | 15:50 entry worst  -6.72% p10  -0.36% | entry time median 10:40
spike entry, ATM IV >= 1.10x 10:00 level       CAGR   9.66 Shrp  1.55 DD   -9.90 | IS  2.78 OOS  0.58 | -top5wk  1.40 | worst wk  -6.72 | yrs 2020:8.0 2021:1.8 2022:1.5 2023:3.0 2024:0.6 2025:1.1 2026:0.1 | spike days 54 (16%)
    spike days: credit vs 15:50 median   +4.3 bp (spike better 76%) | P&L vs 15:50 median   +4.9 bp p10    -6.3 p90   +22.6 sum  +2.09% | IS sum  +1.36% OOS sum  +0.73% | spot at entry vs 15:50 median +0.02%
    spike-day P&L: spike entry worst  -6.17% p10   0.02% | 15:50 entry worst  -6.41% p10  -0.24% | entry time median 11:25
spike entry, ATM IV >= 1.15x 10:00 level       CAGR   9.45 Shrp  1.54 DD   -9.16 | IS  2.73 OOS  0.61 | -top5wk  1.40 | worst wk  -6.72 | yrs 2020:8.6 2021:1.7 2022:1.5 2023:3.0 2024:0.7 2025:1.0 2026:0.3 | spike days 29 (9%)
    spike days: credit vs 15:50 median   +3.0 bp (spike better 72%) | P&L vs 15:50 median   +4.7 bp p10    -5.0 p90   +21.5 sum  +0.84% | IS sum  -0.46% OOS sum  +1.30% | spot at entry vs 15:50 median +0.12%
    spike-day P&L: spike entry worst  -2.30% p10  -0.79% | 15:50 entry worst  -2.99% p10  -0.39% | entry time median 11:10
control: 0.20d put at 11:00 every Friday       CAGR  11.79 Shrp  1.93 DD   -9.53 | IS  3.77 OOS  0.63 | -top5wk  1.79 | worst wk  -7.01 | yrs 2020:11.9 2021:2.4 2022:2.2 2023:5.0 2024:0.9 2025:0.7 2026:0.4
    11:00 vs 15:50, 1.05x non-spike days: credit median   +3.1 bp, P&L median   +3.4 bp sum +18.05% | spike days: 11:00 credit median   +2.5 bp, P&L sum  -3.71%
    11:00 vs 15:50, 1.10x non-spike days: credit median   +3.1 bp, P&L median   +3.4 bp sum +20.88% | spike days: 11:00 credit median   +1.6 bp, P&L sum  -6.54%
    11:00 vs 15:50, 1.15x non-spike days: credit median   +3.0 bp, P&L median   +3.3 bp sum +18.72% | spike days: 11:00 credit median   +0.9 bp, P&L sum  -4.38%
check: same Fridays, chain_1550 15:50 put      CAGR   9.07 Shrp  1.49 DD   -9.25 | IS  2.79 OOS  0.54 | -top5wk  1.36 | worst wk  -6.72 | yrs 2020:8.4 2021:1.7 2022:1.4 2023:3.9 2024:0.5 2025:1.0 2026:0.2
```
