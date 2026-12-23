**Put hedge on stress signals, rerun 2026-12-23 at 15:50 NBBO from chain_1550 cache** (`engine/experiments/swing_wheel/stack_put_hedge.py`).
Added to stack + pullback sleeve. Buy at ask, mark mid, sell bid on day 5 or expiry; 7d puts. CAGR / Sharpe / DD: all | IS 2020-23 | OOS 2024+.

```
stack + sleeve 47.83 / 2.45 / -10.98 | 50.86 / 2.59 / -6.99 | 44.00 / 2.27 / -9.19
always (weekly roll) OTM 3% 7d hold 5 budget 0.25% 42.22 / 2.33 / -11.17 | 45.71 / 2.45 / -6.21 | 37.84 / 2.17 / -9.22 | hedge alone sum -0.273
always (weekly roll) OTM 3% 7d hold 5 budget 0.50% 36.47 / 1.98 / -12.07 | 40.59 / 2.21 / -10.05 | 31.32 / 1.70 / -11.43 | hedge alone sum -0.545
always (weekly roll) OTM 6% 7d hold 5 budget 0.25% 38.09 / 2.11 / -11.33 | 40.52 / 2.24 / -8.16 | 35.02 / 1.95 / -10.75 | hedge alone sum -0.470
always (weekly roll) OTM 6% 7d hold 5 budget 0.50% 28.25 / 1.42 / -18.16 | 30.72 / 1.76 / -13.42 | 25.12 / 1.13 / -18.16 | hedge alone sum -0.940
vol5>30% OTM 3% 7d hold 5 budget 0.25% 46.71 / 2.43 / -10.98 | 49.73 / 2.57 / -6.99 | 42.90 / 2.25 / -9.03 | hedge alone sum -0.054
vol5>30% OTM 3% 7d hold 5 budget 0.50% 45.57 / 2.39 / -10.98 | 48.57 / 2.53 / -6.99 | 41.78 / 2.21 / -8.95 | hedge alone sum -0.108
vol5>30% OTM 6% 7d hold 5 budget 0.25% 45.60 / 2.38 / -10.98 | 48.11 / 2.50 / -6.99 | 42.42 / 2.23 / -9.01 | hedge alone sum -0.105
vol5>30% OTM 6% 7d hold 5 budget 0.50% 43.37 / 2.29 / -10.98 | 45.38 / 2.39 / -6.99 | 40.82 / 2.16 / -8.95 | hedge alone sum -0.210
QQQ day<-2% OTM 3% 7d hold 5 budget 0.25% 46.91 / 2.46 / -10.98 | 48.79 / 2.54 / -6.34 | 44.51 / 2.35 / -8.44 | hedge alone sum -0.046
QQQ day<-2% OTM 3% 7d hold 5 budget 0.50% 45.93 / 2.43 / -10.98 | 46.70 / 2.46 / -6.18 | 44.95 / 2.38 / -8.44 | hedge alone sum -0.092
QQQ day<-2% OTM 6% 7d hold 5 budget 0.25% 46.16 / 2.43 / -10.98 | 48.68 / 2.54 / -6.33 | 42.98 / 2.28 / -10.00 | hedge alone sum -0.081
QQQ day<-2% OTM 6% 7d hold 5 budget 0.50% 44.43 / 2.35 / -11.36 | 46.45 / 2.44 / -6.18 | 41.86 / 2.23 / -11.36 | hedge alone sum -0.162
QQQ<20d MA OTM 3% 7d hold 5 budget 0.25% 45.00 / 2.38 / -11.12 | 48.01 / 2.51 / -6.49 | 41.19 / 2.22 / -9.85 | hedge alone sum -0.136
QQQ<20d MA OTM 3% 7d hold 5 budget 0.50% 42.11 / 2.25 / -11.26 | 45.14 / 2.38 / -6.49 | 38.30 / 2.09 / -11.06 | hedge alone sum -0.272
QQQ<20d MA OTM 6% 7d hold 5 budget 0.25% 42.72 / 2.27 / -11.14 | 45.89 / 2.41 / -6.49 | 38.72 / 2.09 / -10.66 | hedge alone sum -0.242
QQQ<20d MA OTM 6% 7d hold 5 budget 0.50% 37.64 / 2.01 / -12.64 | 40.99 / 2.17 / -6.75 | 33.42 / 1.80 / -12.64 | hedge alone sum -0.485
```

User row "QQQ day<-2%, OTM 3%, 7d, hold 5, budget 0.25%": 46.91 / 2.46 / -10.98 | IS 48.79 / 2.54 / -6.34 | OOS 44.51 / 2.35 / -8.44
vs stack + sleeve 47.83 / 2.45 / -10.98 | IS 50.86 / 2.59 / -6.99 | OOS 44.00 / 2.27 / -9.19. Best of the 16, but: +0.01 Sharpe all, IS -0.05,
OOS +0.08 and OOS DD -8.44 vs -9.19; full-period maxDD unchanged (-10.98); the hedge alone loses (sum -0.046). Not adopted: gain is OOS-only.
