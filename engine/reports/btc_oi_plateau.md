# BTC OI reset to a past plateau level, then stable, then buy (2026-12-23) — REFUTED (keep L30/L90)

Script: `swing_wheel/btc_oi_plateau.py`, output `.cache/btc_oi_plateau.txt`, data `.cache/bybit_btc_oi.parquet` (Bybit BTCUSDT perp daily OI).
Follow-up to `btc_liq_oi.md`: the user asked to replace "OI back to its level 30 or 90 days ago" with "OI back to a level where it stabilised in the past".
Plateau = P-day window (7/14) with OI inside a 5% range, ending on or before the 30d OI max and within LB days (180/365); level = window median.
Reset = OI >= X% under its 30d max and: `last` = at or below (1+tol) x the latest plateau under (1-X) x max (the base the run-up started from);
`any` = within +-tol of any such plateau. Then S days inside 5% (within 30 days) -> buy at close, hold H. Grid 2 modes x X 10/20% x P x LB x tol 3/5% x S 3/7 x H 20/40 = 256 cells.

| stream | all | IS 2020-23 | OOS 2024+ |
|---|---|---|---|
| BTC 20d trend | 38.3/1.02/-55.8 | 62.0/1.29/-55.8 | 15.4/0.61/-32.8 |
| L30 reset S7 H20 (old) | 19.7/0.84/-25.4 | 16.1/0.75/-25.4 | 23.9/0.95/-22.7 |
| L90 reset S7 H20 (old) | 20.9/0.92/-25.4 | 17.3/0.83/-25.4 | 25.1/1.00/-20.2 |
| plateau any X10 P7 LB365 tol5 S7 H20 (best plateau cell) | 12.7/0.61/-26.8 | 3.3/0.25/-26.8 | 24.4/0.95/-22.7 |
| plateau last X10 P7 LB365 tol5 S7 H20 | 9.2/0.49/-26.8 | 3.3/0.25/-26.8 | 16.4/0.72/-22.7 |
| plateau last X10 P7 LB365 tol5 S7 H40 | 12.1/0.56/-33.4 | 12.7/0.60/-20.0 | 11.4/0.51/-33.4 |

OOS Sharpe over the grid: median 0.15 (S7 0.32, S3 0.02; X10 0.22, X20 -0.20); 6% of cells beat the trend's 0.61. The fixed-lag rule had all four X10 S7 cells at 0.70-1.00.
Tails (best cell): 34 trades, median +0.7%, win 53%, best 3 trades = 80% of the log gain, Sharpe without the best 5% of days -1.47. `last` with P14 almost never fires (2-3 trades): the last plateau under 0.9 x max is usually far below.

Overlay on the base (OOS CAGR/Sharpe/maxDD): trend 0.05 + L30 reset 0.05 43.8/2.06/-8.9; trend 0.05 + plateau any H20 0.05 43.8/2.06/-8.9 (corr 0.94 with L30 reset: same trades); trend 0.05 + plateau last H20/H40 0.05 43.0/2.02/-8.9.

Verdict: anchoring the reset to a past plateau does not help. The best plateau cell matches the L30 rule OOS only because it takes the same trades, and it loses IS (0.25 vs 0.75-0.83). The 7-day stabilisation is again what carries the result; the choice of "previous level" adds noise. Keep the L30/L90 candidate (trend 0.05 + reset 0.05).
