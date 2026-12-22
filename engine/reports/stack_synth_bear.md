The live stack in long bear markets (RESEARCH_LOG TODO 2026-12-21 ThetaData list, item 1): wheel_synth_crash.py's synthetic
QQQ wheel (BS at VXN x m, calls on down days, m calibrated to the real wheel's 2020-03+ CAGR) plus the stack's legs, all
Black-Scholes at the same flat vol, marked daily:
  A  held-shares bull put 0.10/0.02 delta, 5 sessions, x2 per 100 shares, on held days with no option open
  3D weekly double calendar: short 5-session 0.15-delta put + call, long the same strikes ~30 DTE, debit 3% of equity,
     closed at the short expiry (long legs at BS with the time left)
  H  2/8% OTM put spread, 30 DTE, x1 equity notional, bought monthly and re-bought after a +3% rally from the last buy;
     take profit at 4x debit, then wait for the next monthly buy ("A+3D take 4x, wait")
shortcut: flat vol (no skew, no term structure): put spreads and calendars are mispriced in crashes, when skew and the
VXN term inversion matter most; legs pay 0.02% of spot per share per leg. Ranks the bear-market tail, not a fill model.
Periods: 2020-03+ (vs the real stack 44.90 / 2.36 / -10.98), 1999-03+, dot-com 2000-03..2002-10, GFC 2007-10..2009-03.
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/stack_synth_bear.py
```
synthetic stack, BS at VXN x m, m = 1.421 (wheel calibrated to 31.31% CAGR 2020-03+); real stack 2020-03+: 44.90 / 2.36 / -10.98
| period | book | CAGR | DD | Sharpe | Omega | Sortino | CVaR5 month | Martin | worst day | worst month |
|---|---|---|---|---|---|---|---|---|---|---|
| 2020-03+ | wheel | 31.31 | -10.55 | 2.67 | 2.66 | 3.86 | -2.64 | 18.66 | -8.50 | -5.91 |
| 2020-03+ | stack | 14.98 | -9.49 | 1.51 | 1.37 | 2.19 | -3.18 | 4.91 | -7.20 | -5.50 |
| 2020-03+ | stack no H | 30.41 | -11.09 | 2.66 | 1.96 | 3.77 | -1.77 | 20.25 | -8.16 | -3.27 |
| 2020-03+ | stack no 3D | 16.13 | -10.70 | 1.66 | 1.55 | 2.30 | -2.55 | 7.22 | -9.28 | -6.59 |
| 2020-03+ | stack no A | 14.43 | -10.04 | 1.51 | 1.36 | 2.21 | -3.26 | 4.49 | -7.20 | -5.89 |
  max-DD window 2025-02-26..2025-07-30 (-9.5%); drop with each leg removed: no A -10.0%, no 3D -6.0%, no H -3.0%; wheel alone -0.2%
| 1999-03+ | wheel | 30.59 | -35.65 | 2.20 | 2.19 | 3.35 | -4.53 | 7.65 | -8.37 | -14.32 |
| 1999-03+ | stack | 12.23 | -39.18 | 1.09 | 1.27 | 1.61 | -4.69 | 0.91 | -8.43 | -16.21 |
| 1999-03+ | stack no H | 26.34 | -46.65 | 1.91 | 1.66 | 2.81 | -5.54 | 4.70 | -9.76 | -21.21 |
| 1999-03+ | stack no 3D | 16.34 | -25.40 | 1.55 | 1.50 | 2.34 | -3.76 | 4.64 | -6.95 | -13.88 |
| 1999-03+ | stack no A | 11.66 | -38.18 | 1.08 | 1.26 | 1.61 | -4.50 | 0.84 | -8.43 | -11.20 |
  max-DD window 2000-01-04..2001-01-02 (-39.2%); drop with each leg removed: no A -38.2%, no 3D -24.3%, no H -45.9%; wheel alone -31.6%
| dot-com 2000-03..2002-10 | wheel | 44.05 | -35.71 | 1.39 | 1.44 | 2.12 | -12.77 | 3.61 | -8.37 | -14.32 |
| dot-com 2000-03..2002-10 | stack | 58.75 | -30.35 | 2.02 | 1.57 | 3.04 | -12.46 | 6.25 | -7.85 | -14.64 |
| dot-com 2000-03..2002-10 | stack no H | 43.53 | -42.89 | 1.35 | 1.35 | 2.00 | -17.29 | 2.72 | -9.15 | -19.66 |
| dot-com 2000-03..2002-10 | stack no 3D | 61.16 | -23.29 | 2.16 | 1.62 | 3.39 | -9.90 | 10.09 | -6.90 | -13.88 |
| dot-com 2000-03..2002-10 | stack no A | 57.41 | -29.32 | 2.10 | 1.59 | 3.18 | -10.32 | 6.14 | -7.88 | -11.01 |
  max-DD window 2000-03-28..2001-01-02 (-30.3%); drop with each leg removed: no A -29.3%, no 3D -22.7%, no H -42.6%; wheel alone -35.7%
| GFC 2007-10..2009-03 | wheel | 29.79 | -18.36 | 1.49 | 1.57 | 2.39 | -4.43 | 9.31 | -5.53 | -4.43 |
| GFC 2007-10..2009-03 | stack | 36.38 | -9.76 | 2.30 | 1.62 | 3.84 | -0.84 | 19.96 | -3.63 | -0.84 |
| GFC 2007-10..2009-03 | stack no H | 27.25 | -14.60 | 1.53 | 1.45 | 2.38 | -4.94 | 8.91 | -4.89 | -4.94 |
| GFC 2007-10..2009-03 | stack no 3D | 39.71 | -12.01 | 2.32 | 1.71 | 3.87 | -0.46 | 20.50 | -4.80 | -0.46 |
| GFC 2007-10..2009-03 | stack no A | 36.61 | -10.24 | 2.34 | 1.64 | 3.99 | -0.84 | 19.92 | -3.65 | -0.84 |
  max-DD window 2008-09-19..2008-10-09 (-9.8%); drop with each leg removed: no A -10.2%, no 3D -11.9%, no H -14.6%; wheel alone -17.0%
```
