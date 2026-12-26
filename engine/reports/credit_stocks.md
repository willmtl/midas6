# Wide credit spread as a stock-buying signal (2026-12-26)

Script: `engine/experiments/credit_stocks.py`; full output `credit_stocks.txt`. Follow-up idea from `credit_wide.md`
(stocks beat high-yield bonds in 4 of 6 wide-spread episodes since 2007).

## Method
- Daily Baa minus 10y spread (FRED BAA10Y, 1986+, used one day after its date). Triggers, trailing-10y percentiles:
  wide (spread >= 80th pct), turn (wide and spread >= 10% off its 60-day max), widen (60-day change >= 80th pct).
  Episode = first day on after 60 sessions off.
- SPY (1996+) and QQQ (1999+) total return (dividends on ex-date) 20/60/120/250 sessions after each episode, against
  the same horizon over all days. IS <= 2014, OOS 2015+. Per-episode lists, no mean verdict.
- Main strategy: SPY or QQQ overlay active while the trigger is on, refit with mix_sweep's objective (2020-04+).

## Result
Turn trigger, SPY 250 sessions after (all 9 episodes): 1998 +21.0, 2000 -17.0, 2002 +18.7, 2008-04 -35.5,
2009-01 +23.9, 2011 +16.1, 2012 +26.8, 2016 +21.4, 2020 +56.3. QQQ 2000 -49.3, 2008 -29.2.
[… 18 lines elided …]
  +0.6pp CAGR, all in 2020 (+164% vs +159%), OOS 55.4 vs 55.3. Refuted as an overlay (2020-04+ holds only 2020 and
  2022). Now 1.60pp, 14th pct (trigger 2.24pp). Report: `reports/credit_stocks.md`.
