## Sharpe-3 round 29: earnings-announcement premium and term-structure-timed short vol (2026-12-23) — refuted

Code: `backend/sharpe3_r29.py` (writes `backend/_eq_r29.csv`). p4 daily returns are now saved to `backend/_p4.csv` (from `sharpe3.py`, everything before round 9), so a new stream can be tested in minutes. Blend: stream scaled to 10% IS vol (z), p4 + k·z, with k picked on IS (2020-03-03..2022) from 0..2 in steps of .25.

1. **Earnings-announcement premium** (Frazzini-Lamont, Savor-Wilson). Long each of the 419 names in `_alt/earnings.parquet` (EODHD) for the n trading days ending on the reaction day (the report day if BeforeMarket, else the next day), short SPY beta 1, 5 bp per side. The daily stream is the mean over open positions. Caveat: EODHD gives the realized report date.
2. **Short vol timed by VIX / VIX3M**: hold SVXY the day after the ratio closed below a threshold, else cash; charged BIL for financing.

| Stream | IS | OOS | OOS minus 10 best | corr p4 | IS k | p4 + k·z IS / OOS | p4 + .5 z OOS |
|---|---|---|---|---|---|---|---|
| EA premium 1d | 0.21 | 0.18 | −0.60 | 0.04 | 0 | 2.95 / 2.53 | 2.48 |
| EA premium 3d | 0.92 | −0.05 | −0.83 | 0.05 | .5 | 2.99 / 2.45 | 2.45 |
| EA premium 5d | 0.97 | 0.16 | −0.49 | 0.04 | .5 | 3.01 / 2.52 | 2.52 |
| SVXY VIX/VIX3M < .85 | −0.87 | −0.29 | −0.91 | 0.14 | 0 | 2.95 / 2.53 | 2.42 |
| SVXY < .90 | 0.10 | −0.30 | −0.72 | 0.21 | 0 | 2.95 / 2.53 | 2.30 |
| SVXY < .95 | 0.22 | 0.14 | −0.33 | 0.30 | 0 | 2.95 / 2.53 | 2.37 |
| SVXY < 1 | 0.66 | 0.55 | 0.10 | 0.33 | 0 | 2.95 / 2.53 | 2.43 |

The EA premium's IS Sharpe comes from 2020 (3d: 2.84, 5d: 2.38); in 2021+ it is about 0 in every year. The anomaly is gone in large caps. Timed short vol is correlated with p4 (0.14–0.33) and loses in 2022, 2024 and 2026.

Verdict: refuted. Best result unchanged: p4 + .5 EY, OOS 2.62.
