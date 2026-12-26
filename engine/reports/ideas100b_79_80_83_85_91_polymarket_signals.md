# Polymarket odds as market signals (12-26 #79 #80 #83 #85, 12-25 #91)

Script: `engine/experiments/ideas100b/n_pm_signals.py` (harness `mixh.py` + `xh.py`, data via `pmh.py`); raw output `ideas100b_79_80_83_85_91_polymarket_signals.txt`.
Baseline (main strategy, unlevered idle-capital-to-stack mix): 67.3% CAGR / 2.97 Sharpe / -12.5% DD; IS 2020-23 77.4% / 3.10; OOS 2024+ 55.3% / 2.80; ex top 10 days 55.0% / 2.71.

Data: `polymarket_hist/` 12-hour price points. A day's value = the 12:00 UTC point (before the US open), applied with one more session lag,
so every trade starts at the close after the signal day. Polymarket history covers 2024-2026 only, so the house IS (2020-23) has no
signal; event studies split H1 (to 2025-06) / H2 (2025-07+). Stack gates still print the full house rows.

| # | idea | verdict | key numbers |
|---|---|---|---|
| 12-26 #79 | recession odds +10 pts in 20 days -> stack at 50% | REFUTED | only 2 episodes (2025-03-04..03-31, 2025-04-03..05-02); stack next 20 sessions +3.3% and +7.8% (stack did well after both). Gate: main 66.7% / 2.97, OOS 53.8% / 2.80 (vs 55.3%), ex top 10 days 54.5% |
| 12-26 #80 | Trump 2024 win-odds swings -> XLE, KRE, IBIT (up) / ICLN, TAN (down) | REFUTED (too few events) | days with a 4+ pt move: 1-3 per half per ETF; corr(odds change, next-day excess vs SPY) XLE +0.08, KRE +0.17, IBIT +0.01, ICLN -0.04, TAN +0.02. Only election night moved the sectors (KRE +10.9%, TAN -13.4% vs SPY), and that was not tradable from the odds |
| 12-26 #83 | tariff odds jump -> skip new calendars (tested as stack off 5 sessions) | REFUTED | 33 tariff markets, 29 escalation days (all 2025). QQQ next 5d after escalation: H1 median -2.36% (n 16) vs +0.74% other days; H2 +0.49% (n 13) vs +0.39%. Stack next 5d H1 +0.02% vs +0.27%; H2 +0.79% vs +0.66%. Gate: main 63.9% / 2.89, OOS 48.0% / 2.59 |
| 12-26 #85 | uncertainty index (mean daily odds change of politics/economy markets) -> stack at 50% in top tercile | REFUTED | 867 index days (2023-09..2026-03). Top tercile stack next 5d: H1 median +0.15% vs +0.47% off; H2 +0.87% vs +0.53% (flips). Gate: main 60.9% / 2.86, OOS 43.7% / 2.58, ex top 10 days 49.0% |
| 12-25 #91 | Polymarket Fed-decision odds vs fed funds futures; trade TLT/QQQ on divergence | REFUTED with a proxy; futures version BLOCKED | expected move at the next meeting, 705 days, 16 meetings. Polymarket *follows* the bill market: corr with the 3-month bill change of the day before +0.24, same day +0.03, next day -0.06. Dovish shifts of 5+ bp: only 3 days (TLT next 5d median -2.0%). No fed funds futures or 2-year yield cached |

## Notes per idea
- **#79**: the two 2025 episodes were the tariff sell-off; the stack (puts plus shares) earned well through both, so cutting it costs.
  Current-year recession markets exist only from 2024-08; no 2026 market in the cache.
- **#80**: the daily odds moved 4+ points on very few days before the election (median daily move 0.2 pts, 99th pct 5 pts).
  Sector excess on those days is noise. The idea cannot be judged on one election.
- **#83**: escalation days in H1 (Feb-Apr 2025) did come before QQQ falls, but the stack did fine, and H2 escalations were followed by gains.
  The gate removes good stack days (OOS CAGR -7 pts). Relief days were followed by good 5-day QQQ (H1 +0.90%, H2 +0.98% median) —
  noted only, it is the same tariff episode.
- **#85**: the top uncertainty tercile was bad for the stack in H1 and good in H2. Gate cuts 23% of days and costs 6 pts OOS CAGR.
- **#91**: with bills as the rates market, Polymarket lags by a day, so it is not an early signal. The real test (fed funds futures or
  2-year yield intraday) needs data we do not have (CME futures history is not free; FRED DGS2 is free and small but daily, it would
  not settle a lead of hours).

## Method
- #79 active market: "U.S. Recession in 2024?" until 2024-09-26, "U.S. recession before May 2025?" until 2025-01-07, then "US recession in 2025?".
- #83 markets: questions containing "tariff" (Powell-speech and joke markets dropped); relief type = lower / reduce / remove / agreement,
  sign flipped. Escalation day = an imposition market +15 pts or a relief market -15 pts in a day.
- #85: markets priced 5-95c both days, 3+ days before the scheduled end, at least 20 markets a day; 5-day mean, trailing 120-day rank terciles.
- #91: expected change = sum(p x move) / sum(p) over the meeting's outcome markets (-50 for 50+, -75 for 75+, +25 for hikes); next meeting only.
- Gates: `gate()` in mixh.py, 20 bp per position change (2 bp row also printed), main weights and refit.
