# Sharpe-3 round 39: implied vs forecast volatility (VXN minus GARCH, VXN minus realized) as gates and sizing (2026-12-24)

Script: `backend/sharpe3_round39.py`. Data: FRED VXNCLS (Nasdaq-100 30d implied vol, close, exported to `backend/_vxn.csv`), QQQ daily closes.
Base: four-signal portfolio (p4), round-33 turbulence gate, + .5 earnings yield (EY). IS = 2020-03-03..2022, OOS = 2023+. All signals applied the next day.

- **GARCH(1,1) (backlog 6):** grid-fit on QQQ 2005-2019 only, variance-targeted: alpha .16, beta .78. Forecast = average vol over the next 21 days. corr(VXN, forecast) .81.
- **Variance premium proxy (backlog 5):** VXN - realized 21d vol. A real variance-swap replication still needs the option strip (ThetaData).
- Deciles = trailing 252d 10th/90th percentile of each premium.

p4 inside vs outside each decile:

| premium, decile | days IS / OOS | inside IS | inside OOS | outside IS | outside OOS |
|---|---|---|---|---|---|
| VXN - GARCH, bottom | 100 / 141 | 1.43 | 1.61 | 3.15 | 2.70 |
| VXN - GARCH, top | 148 / 99 | 3.55 | 5.82 | 2.79 | 2.18 |
| VXN - realized, bottom | 103 / 140 | 2.15 | 2.87 | 3.15 | 2.47 |
| VXN - realized, top | 74 / 123 | 5.35 | 2.17 | 2.64 | 2.58 |

VXN - GARCH is the first conditioning signal in this series that points the same way in both halves: p4 is weak when implied sits below the GARCH forecast and strong when it sits far above.
The OOS top decile holds up without its 5 best days (4.76) and in every year (2024 3.51, 2025 9.83, 2026 4.98). It overlaps turbulence-hot days on 24 IS / 15 OOS days.

Sizing on top of turbulence + .5 EY:

| variant | IS | OOS | OOS no-10-best |
|---|---|---|---|
| turbulence + .5 EY (reference) | 3.22 | 2.88 | 2.47 |
| VXN - GARCH bottom x.5 | 3.19 | 2.84 | 2.41 |
| VXN - GARCH top x.5 | 3.26 | 2.70 | 2.28 |
| VXN - realized bottom x.5 | 3.21 | 2.81 | 2.38 |
| VXN - realized top x.5 | 3.09 | 2.94 | 2.53 |
| VXN - GARCH top x1.25 | 3.12 | 2.94 | 2.52 |
| VXN - GARCH top x1.5 | 3.02 | 2.97 | 2.54 |
| VXN - GARCH top x2 | 2.81 | 2.99 | 2.56 |
| VXN - GARCH top x1.25, bottom x.5 | 3.09 | 2.90 | 2.46 |
| VXN - GARCH top x2, bottom x.5 | 2.77 | 2.94 | 2.50 |

2024 stays weak in every variant (1.02-1.31).
Why the consistent sign does not become Sharpe: the bottom decile still earns positive returns (1.4-1.6), so halving it loses return as well as risk. The top decile falls on high-vol days, so sizing up adds volatility about as fast as return.
In sample every sizing variant scores below the reference (3.12 down to 2.77), so an in-sample choice keeps plain turbulence + .5 EY. The OOS-best 2.99 is picked out of sample and still below 3.

Verdict: not adopted. VXN - GARCH is a real conditioning signal (same sign in both halves, survives dropping best days), but it does not raise Sharpe as a size overlay. The honest best stays about 2.8 OOS.
Possible next use: as an entry filter for the short-premium legs (backlog 9, vol-of-vol gate for the weekly double calendar), which needs option quotes.
