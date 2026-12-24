# Asymmetric beta to SPY on small caps (2026-12-24): refuted

User idea: small caps follow SPY, so treat them as beta and buy the names with asymmetric beta (more up-capture than
down-capture). Script `engine/experiments/smallcap_asym_beta.py`, raw output `smallcap_asym_beta.txt`.

Setup: flagship point-in-time panel (month-end cap < $2B, 20-day $vol >= $5M; 786 names, about 107 live per month),
smallcap_signals.py bad-print mask. Each month end, trailing 252 days: up-beta (SPY-up days) minus down-beta (SPY-down
days). Monthly quintiles, equal weight, 25 bp a side on turnover, 2016-02..2026-12.

## 1. The asymmetry does not persist
Rank correlation of trailing-year asymmetry with next-year asymmetry: median -0.004, positive in 49% of 119 months
(2016-23 between -0.10 and +0.05; 2024 +0.12, 2025 +0.15). Up/down beta asymmetry in small caps is noise: you cannot pick
the names that will have it.

## 2. Books (CAGR / Sharpe / max drawdown; Sharpe 2016-19 / 2020-23 / 2024+; without best 10 days)

| book | all | by period | ex best 10 | beta |
|---|---|---|---|---|
| most up-asymmetric fifth | 9.0% / 0.42 / -72% | 0.87 / 0.05 / 0.57 | 0.17 | 1.37 |
| most down-asymmetric fifth | 12.6% / 0.50 / -71% | 0.62 / 0.30 / 0.76 | 0.22 | 1.37 |
| whole universe, equal weight | 14.2% / 0.60 / -49% | 1.06 / 0.42 / 0.58 | 0.36 | 1.28 |
| up-asym minus down-asym | -8.2% / -0.15 / -82% | 0.35 / -0.37 / -0.32 | -0.39 | 0.00 |
| up-asym minus universe | -3.8% / -0.15 / -68% | 0.23 / -0.76 / 0.21 | -0.44 | 0.09 |

Both extreme fifths trail the plain universe with deeper drawdowns (they are just the most volatile names); the user's side
(up-asymmetric) is the worst. The down-asymmetric side doing slightly better matches Ang/Chen/Xing 2006 (downside beta paid).

## 3. Stack (2.19 / IS 2.42 / OOS 1.91) + k x book
Every variant lowers it: +0.25x up-asymmetric 1.79 / 1.86 / 1.71; +0.25x long-short 1.84 / 2.00 / 1.64; best
+0.25x down-asym minus universe 2.11 / 2.26 / 1.95.

Verdict: refuted. No persistence, no return, no stack add.
