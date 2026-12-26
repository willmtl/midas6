# New idea 13: assigned-shares exit on the noise-band sell signal (2026-12-26)

**Verdict: REFUTED.** Selling assigned shares on the noise-band down signal makes the typical bad week smaller but locks
in losses that the covered calls would have recovered, so total return falls and the worst case gets no better.
- Wheel with covered-call exit only (base): 6.81% CAGR / 0.56 Sharpe / -20.53% DD, IS 0.69, OOS 0.38, -top5wk 0.25,
  worst week -10.18%. 37 assignment episodes: median +0.90%, p10 -6.69%, worst -14.39%, sum -25.25% of equity.
- Exit at the signal check: 6.00% / 0.73 / -20.06%, IS 0.56 (lower), OOS 1.13, -top5wk 0.52, worst week -11.73%
  (worse). 49 episodes (45 noise-band exits, shares held 48 sessions vs 516): median -0.82%, p10 -4.05%, worst -16.35%,
  sum -68.31%. Weeks below -3%: 9 vs 16. Same 14 episodes in both: variant minus base median -1.43%, sum +0.34%.
- Exit at the 16:00 close: 2.69% / 0.36 (worse in both halves). Downtrend gate (QQQ below 50-day mean): 3.88% / 0.44,
  IS 0.09, OOS 1.17; worst episode -16.35%.
- Lower CAGR, IS Sharpe lower, worst week and worst episode worse. Only the OOS Sharpe and the count of bad weeks
  improve, which is not enough. The signal often fires near the low of a dip: puts sold the next day get assigned again
  (49 episodes vs 37).

Method: `engine/experiments/ideas100b/n13_nbexit.py`; daily QQQ wheel on chain_1550 15:50 quotes, 2020-02..2026-11
(1m bars end 2026-11). 0.20-delta put ~7 DTE, sized equity / strike. When assigned, 0.30-delta covered call ~7 DTE until
called away. Bid fills, expiry at the 16:00 close, dividends on held shares, idle cash earns nothing. Noise-band down
signal as in noise_band.py (first :00/:30 check from 10:00 to 15:30 closing below LB) from the cached bars1m_m. Shares
sold at that check's 1m close less 1 bp, call bought back at the 15:50 ask, new put the next session.

```
1m days 1737 (2020-01-02 .. 2026-11-30); noise-band down-signal days 512
chain days used 1716 (2020-02-03 .. 2026-11-30)
  [None] sessions holding shares 516 of 1716
base: covered-call exit only                   CAGR   6.81 Shrp  0.56 DD  -20.53 | IS  0.69 OOS  0.38 | -top5wk  0.25 | worst wk -10.18 | yrs 2020:0.5 2021:2.7 2022:-0.5 2023:3.0 2024:1.3 2025:0.1 2026:0.0
    assignment episodes                      episodes  37 | ret % median   0.90 p10  -6.69 worst  -14.39 sum  -25.25 | days median   21 max   70 | exits: called 36, open 1
      IS 2020-23                             episodes  21 | ret % median   0.90 p10  -6.31 worst  -14.39 sum  -12.21 | days median   21 max   70 | exits: called 21
      OOS 2024+                              episodes  16 | ret % median   0.58 p10  -6.72 worst   -7.70 sum  -13.04 | days median   24 max   70 | exits: called 15, open 1
  [sig] sessions holding shares 48 of 1716
noise-band exit at the signal check            CAGR   6.00 Shrp  0.73 DD  -20.06 | IS  0.56 OOS  1.13 | -top5wk  0.52 | worst wk -11.73 | yrs 2020:0.0 2021:1.3 2022:-0.5 2023:6.6 2024:1.9 2025:0.7 2026:1.1
    assignment episodes                      episodes  49 | ret % median  -0.82 p10  -4.05 worst  -16.35 sum  -68.31 | days median    7 max   15 | exits: noise-band 45, called 4
      IS 2020-23                             episodes  26 | ret % median  -0.89 p10  -4.98 worst  -16.35 sum  -48.82 | days median    7 max   15 | exits: noise-band 24, called 2
      OOS 2024+                              episodes  23 | ret % median  -0.82 p10  -3.01 worst   -4.28 sum  -19.49 | days median    7 max   15 | exits: noise-band 21, called 2
  [close] sessions holding shares 48 of 1716
noise-band exit at the 16:00 close             CAGR   2.69 Shrp  0.36 DD  -18.24 | IS  0.47 OOS  0.20 | -top5wk  0.13 | worst wk  -7.72 | yrs 2020:0.1 2021:2.2 2022:-1.2 2023:6.0 2024:0.6 2025:-0.1 2026:0.3
    assignment episodes                      episodes  49 | ret % median  -1.28 p10  -5.42 worst  -12.55 sum  -90.12 | days median    7 max   15 | exits: noise-band 45, called 4
      IS 2020-23                             episodes  26 | ret % median  -1.31 p10  -5.63 worst  -12.55 sum  -54.54 | days median    7 max   15 | exits: noise-band 24, called 2
      OOS 2024+                              episodes  23 | ret % median  -0.83 p10  -4.24 worst   -6.73 sum  -35.58 | days median    7 max   15 | exits: noise-band 21, called 2
  [gate] sessions holding shares 174 of 1716
noise-band exit, only in downtrend             CAGR   3.88 Shrp  0.44 DD  -20.06 | IS  0.09 OOS  1.17 | -top5wk  0.18 | worst wk -11.73 | yrs 2020:-0.3 2021:1.4 2022:-1.6 2023:1.9 2024:1.2 2025:0.7 2026:1.6
    assignment episodes                      episodes  52 | ret % median  -0.77 p10  -4.57 worst  -16.35 sum  -70.51 | days median   10 max   35 | exits: noise-band 38, called 14
      IS 2020-23                             episodes  27 | ret % median  -2.44 p10  -5.57 worst  -16.35 sum  -57.15 | days median   10 max   35 | exits: noise-band 21, called 6
      OOS 2024+                              episodes  25 | ret % median  -0.33 p10  -3.31 worst   -6.07 sum  -13.36 | days median    9 max   28 | exits: noise-band 17, called 8
noise-band exit at the signal check: paired episodes 14 (noise-band exits 14) | variant - base, % of equity: median -1.43 p10 -3.40 p90 +3.95 sum +0.34 | base worst 5 [-14.39, -5.82, -5.19, -3.93, -0.43] -> variant same episodes [np.float64(-3.91), np.float64(-2.19), np.float64(-2.62), np.float64(0.15), np.float64(-3.01)]
    weeks below -3%: base 16 variant 9
noise-band exit at the 16:00 close: paired episodes 14 (noise-band exits 14) | variant - base, % of equity: median -1.63 p10 -3.71 p90 +3.12 sum -7.30 | base worst 5 [-14.39, -5.82, -5.19, -3.93, -0.43] -> variant same episodes [np.float64(-6.0), np.float64(-2.69), np.float64(-4.15), np.float64(-0.84), np.float64(-2.07)]
    weeks below -3%: base 16 variant 7
noise-band exit, only in downtrend: paired episodes 12 (noise-band exits 10) | variant - base, % of equity: median -0.92 p10 -4.50 p90 +3.49 sum -6.13 | base worst 5 [-14.39, -5.82, -3.93, -0.43, -0.11] -> variant same episodes [np.float64(-3.91), np.float64(-2.19), np.float64(-1.77), np.float64(-3.01), np.float64(-0.47)]
    weeks below -3%: base 16 variant 15
```
