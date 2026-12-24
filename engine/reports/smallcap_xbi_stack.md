# Full live stack on XBI (biotech ETF), 2026-12-24: NOT ADOPTED

Question (user: "try everything that worked before but on small cap, especially bio"): run the whole live QQQ stack on XBI
with the same rules: wheel (7d 0.20-delta puts, 0.50-delta calls on weak days, rolled), held-shares bull put spread,
3 weekly 0.15-delta double calendars (VIX > 13), monthly protective put spread (2%/8%, re-struck after +3%, sold at 4x).

Code: `engine/experiments/smallcap/smallcap_stack.py XBI`, run through `smallcap/_offline.py` (QUOTE=15:50, THREADS=1).
Data: ThetaData NBBO at 15:50, chain_1550/XBI 2020-2026.

Limits of this run:
- XBI chains for 2024-08-16..2024-12-31 are missing (the ThetaData key was blocked by another terminal, "Invalid session ID").
  `_offline.py` treats missing days as no chain, so no new trades open in that window. Rerun without `_offline.py` after
  `fetch_chains.py XBI:2024`.
- Calendars at 15:50 (live trades them at 15:30; 15:30 chains blocked by the same key problem).
- Fills follow the existing wheel/calendar/spread functions. XBI's measured spread (7d 3-6% OTM: 16% of mid, 39-47% in
  2025-26, see smallcap_etf_liquidity.md) is about twice QQQ's, so these results are, if anything, optimistic.

## Result (CAGR / Sharpe / max drawdown; IS 2020-23, OOS 2024+)

| variant | all | IS | OOS |
|---|---|---|---|
| XBI wheel alone | 18.37% / 0.91 / -35.70% | 7.56% / 0.43 / -35.70% | 33.91% / 1.66 / -15.75% |
| + held-shares bull put spread | 21.99% / 0.97 / -37.32% | 9.91% / 0.51 / -37.32% | 39.53% / 1.63 / -15.99% |
| + 3 double calendars | 21.76% / 0.99 / -29.15% | 12.24% / 0.60 / -29.15% | 35.22% / 1.65 / -12.73% |
| + protective put spread | 14.91% / 0.88 / -25.80% | 7.15% / 0.46 / -25.80% | 25.75% / 1.60 / -10.07% |
| XBI full stack | 21.87% / 1.05 / -24.47% | 14.33% / 0.72 / -24.47% | 32.33% / 1.57 / -10.81% |
| 3 XBI double calendars alone | 1.72% / 0.24 / -19.92% | 3.72% / 0.75 / -6.55% | -0.80% / -0.01 / -19.92% |
| QQQ live stack (reference) | 44.84% / 2.36 / -10.98% | 46.65% / 2.52 / -7.27% | 44.11% / 2.24 / -9.19% |

Tails (not the mean):
- XBI wheel alone: best 5 days are 26% of log gain, best 3 months 29%; Sharpe without the best 5 days 0.69; worst day -12.2%,
  worst month -16.7%.
- XBI full stack: best 5 days 23%, best 3 months 27%; Sharpe without the best 5 days 0.83; worst month -13.2%.
  Its best day (2020-03-13, +12.1%) alone is a big share.
- IS vs OOS split: IS 2020-23 is weak (full stack Sharpe 0.72, wheel 0.43, XBI fell ~60% from its 2021 high). OOS is good
  because XBI rallied in 2024-25. The result follows XBI's direction more than any option edge.

## Blend with the QQQ live stack (daily rebalanced weights)

Correlation: daily +0.15, weekly +0.19.

| QQQ stack / XBI full stack | all | IS | OOS |
|---|---|---|---|
| 100 / 0 | 44.84% / 2.36 / -10.98% | 46.65% / 2.52 / -7.27% | 44.11% / 2.24 / -9.19% |
| 90 / 10 | 42.75% / 2.43 / -9.90% | 43.46% / 2.57 / -8.81% | 43.25% / 2.35 / -8.14% |
| 80 / 20 | 40.61% / 2.46 / -10.36% | 40.25% / 2.54 / -10.36% | 42.31% / 2.44 / -7.11% |
| 70 / 30 | 38.41% / 2.43 / -11.89% | 37.02% / 2.43 / -11.89% | 41.32% / 2.49 / -6.93% |
| 50 / 50 | 33.89% / 2.13 / -14.95% | 30.52% / 1.96 / -14.95% | 39.14% / 2.40 / -6.79% |

The 10-20% blend lifts the Sharpe (2.36 -> 2.43-2.46) but costs 2-4 points of CAGR. The Sharpe gain is almost all OOS;
IS is about flat (2.52 -> 2.54-2.57) and the IS drawdown gets worse at 20%+.

Verdict: not adopted. The XBI stack is a weaker copy of the QQQ stack (Sharpe 1.05 vs 2.36), driven by XBI's direction
(IS 0.72), with spreads twice as wide and getting wider. The 10-20% blend is a small diversification gain that appears
only OOS and costs CAGR; not worth the extra spread risk. Reopen only if the 2024 H2 rerun and real XBI fills (paper)
show the OOS holds.

## Rerun with full 2024 data (2026-12-24, later)
2024-08-16..12-31 chains fetched through the thetadata Python library directly (`THETA_DIRECT=1`, Terminal session dead);
rerun without `_offline.py`. CAGR / Sharpe / max drawdown:

| variant | all | IS | OOS |
|---|---|---|---|
| XBI wheel alone | 18.73% / 0.91 / -35.70% | 7.56% / 0.43 / -35.70% | 34.86% / 1.64 / -15.75% |
| XBI full stack | 23.20% / 1.09 / -24.47% | 14.33% / 0.72 / -24.47% | 35.66% / 1.63 / -10.78% |
| QQQ stack 80% + XBI full stack 20% | 40.94% / 2.48 / -10.36% | 40.25% / 2.54 / -10.36% | 43.10% / 2.47 / -7.09% |
| QQQ stack alone | 44.84% / 2.36 / -10.98% | 46.65% / 2.52 / -7.27% | 44.11% / 2.24 / -9.19% |

Daily corr +0.15, weekly +0.17. XBI full stack: best 5 days 21% of log gain, Sharpe without best 5 days 0.87.
Verdict unchanged: not adopted (blend gain is OOS only, costs about 4 points of CAGR, fills optimistic for XBI spreads).
