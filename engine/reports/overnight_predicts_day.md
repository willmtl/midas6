# Does the Nasdaq overnight move predict the next session? (2026-12-23) — no

Script: `engine/experiments/overnight_predicts_day.py` (yfinance QQQ, 1999-03-11..2026-12-21, 6,987 days).
Overnight = QQQ open / prior close - 1 (the 09:30 open prices in what NQ futures did overnight; NQ=F daily bars
run 18:00-17:00 ET and can't split night from day). Day = close / open - 1, the part still tradable after seeing the night.

| sample | corr | same sign | follow book (long/short open->close in night's direction) | ex-10-best |
|---|---|---|---|---|
| all | -0.016 | 49.6% | -1.1bp/day t -0.6, Sharpe -0.12 | -2.2bp t -1.3 |
| 1999-2008 | -0.037 | 49.4% | -5.0bp t -1.3 | -8.1bp t -2.1 |
| 2009-2019 | +0.003 | 49.2% | +1.2bp t +0.7 | -0.3bp t -0.2 |
| 2020-2026 | +0.019 | 50.5% | +0.9bp t +0.3 | -1.5bp t -0.5 |
| first half | -0.023 | 49.4% | -3.0bp t -1.0 | -5.1bp t -1.8 |
| second half | -0.003 | 49.8% | +0.8bp t +0.4 | -0.5bp t -0.3 |

Tails split by overnight bucket (day mean, t): no bucket holds across eras.
- Night <= -2%: +40bp t 1.3 (n 127) but up only 46.5% of days: a few huge rebounds, 2020+ +5bp t 0.1.
- Night >= +2%: +27bp t 1.1 (n 139); 2020+ +4bp t 0.1.
- Night +1..2%: -34bp t -2.1 in 1999-08, +32bp t 2.9 in 2009-19, +7bp t 0.6 in 2020+: sign flips.
- Night -0.5..-0.25%: +15bp t 1.8 in 2020+ only, ~0 before.

Verdict: the overnight futures move is already in the open price; after the open it says nothing about the
session's direction (coin flip, corr ~0, every era). Refuted as a signal. Related: stock-level gap studies in
RESEARCH_LOG (news-day gaps, Akbas daytime reversals, SPY gap up) also refuted.
