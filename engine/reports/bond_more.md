# Buy bonds while they are cheap, part 2: real ETF prices, TIPS, corporates, and inside the main strategy (2026-12-26)

Script: `engine/experiments/bond_more.py`; full output `bond_more.txt`. Part 1: `bond_value.md` (synthetic 10y, 1962+).

## Method
- Real ETF total returns: split-adjusted close plus dividends on the ex-date (`income_etfs.total_return`). TLT, IEF
  (Treasuries), TIP (TIPS), LQD (investment-grade corporate), HYG (high yield). 2003+ (HYG 2007+).
- "Cheap" signal, month-end FRED (1-day lag): TLT/IEF 10y minus 3m bill; TIP 10y real yield (DFII10); LQD and HYG Baa
  minus 10y spread (BAA10Y; shortcut for HYG: FRED's free HY OAS history is only 3 years).
- Switch: hold the ETF next month when the signal is in the top 40% of its trailing 10 years, else T-bills. IS <= 2014,
  OOS 2015+. Sharpe on excess over bills; CAGR with the 6 best months dropped as the tail check.
- Main strategy: each ETF added to mix_sweep as an overlay (always on, and gated by the cheap signal), weights refit with
  mix_sweep's objective (max CAGR with IS Sharpe >= 3.1).

## Result: OOS 2015+ (CAGR % / Sharpe on excess / max DD %; bills 2.16% CAGR)
| ETF | always hold | cheap switch (months on) | cheap tercile, fwd 12m excess median |
|---|---|---|---|
| TLT | -0.91 / -0.16 / -47.6 | 0.54 / -0.38 / -17.4 (6%) | -16.4%, win 0%, n 5 |
| IEF | 1.05 / -0.14 / -23.2 | 1.27 / -0.39 / -8.3 (6%) | -6.8%, win 0%, n 5 |
| TIP | 2.21 / 0.03 / -13.9 | 1.42 / -0.18 / -6.7 (47%) | +0.1%, win 41%, n 66 |
| LQD | 2.38 / 0.07 / -23.3 | 3.67 / 0.66 / -1.2 (10%) | +5.9%, win 100%, n 12 |
| HYG | 4.07 / 0.30 / -15.3 | 3.17 / 0.34 / -7.3 (10%) | +12.9%, win 100%, n 12 |

IS (2003-2014): the Treasury switch helped (TLT 5.97 / 0.49 / -12.3 vs hold 5.51 / 0.36 / -21.8); TIP switch was
on only 2% of months; LQD switch equal to holding (3.85 both); HYG switch below holding (5.07 vs 5.70).

Main strategy (2020-04+, 67.3% / 2.97 / -12.5%): the refit gives every bond sleeve 0% weight, always-on and gated, for
all five ETFs: the row stays 67.3 / 2.97 / -12.5. Correlation to the stack: TLT -0.01, IEF +0.02, TIP +0.06,
LQD +0.15, HYG +0.32. The main strategy has no idle cash; a bond slice can only replace the stack, which earns far more.

## Verdict
- Treasuries and TIPS: refuted. With real prices the cheap-Treasury switch lost to bills after 2015; the TIP real-yield
  signal made TIP worse. TIP is at its 99th percentile now (real yield 2.87%), which this signal calls the strongest
  buy, and the OOS evidence says that signal does not work.
- Corporate credit after a spread blowout (LQD, HYG): near-miss. The cheap months OOS are 12 months from 2 episodes
  (2020-03 and 2022), all winners; HYG's switch still trails holding HYG. Too few episodes to adopt. Spread is at its
  15th percentile now: not cheap, so nothing to act on today.
- Inside the main strategy: refuted, 0% weight.
