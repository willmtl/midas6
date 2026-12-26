# Buy corporate bonds when the credit spread is wide? (Moody's Baa, 1919-2026)

Script: `engine/experiments/credit_wide.py`; full output `credit_wide.txt`. Follows `bond_more.md`, where LQD/HYG after a
wide Baa-10y spread was the only near-miss (12 OOS months, mostly 2020).

## Data and method
- FRED monthly CSVs (curl'd 2026-12-26 into `engine/.cache/fred`): BAA, AAA (1919+), GS10 (1953+), TB3MS (1934+).
  Monthly averages, so a signal for month m is used from month m+1.
- Synthetic Baa long-bond total return from the Baa yield (par-bond duration/convexity, 20y). Check: monthly corr with
  LQD 0.57, with HYG 0.40 (weak proxy for high yield). SPY (1993+) and HYG (2007+) real total returns per episode.
- Spread = Baa minus Aaa (default risk only, 1919+). Three triggers, episode = first month on after 12 months off:
  wide (spread >= 80th pct of trailing 10y), widen (6m change >= 80th pct), turn (wide and spread already off its 3m peak).
- Switch: hold Baa when on, else bills. IS 1934-1989, OOS 1990+. Per-episode tables, no mean verdict.

## Result
| trigger | episodes | Baa minus bills 12m: IS <1990 median / win | OOS 1990+ median / win | switch vs always Baa (Sharpe on excess) IS / OOS |
|---|---|---|---|---|
[… 29 lines elided …]
SPY 12m beat HYG in 4 of 6 wide episodes since 2007 (2020 +56.2 vs +18.9). Now: Baa-Aaa 0.45pp, 3rd pct of its
10y (trigger 1.04pp). Report: `reports/credit_wide.md`.
