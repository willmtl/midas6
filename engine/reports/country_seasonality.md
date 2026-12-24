# Country-ETF seasonality and its front-run (video yNsWPmTiFlQ, Quantpedia)

Claim: countries have cross-sectional return seasonality, the same calendar month repeating. Because investors front-run it,
ranking this month on the history of next month (t-11) should work better than the classic same-month signal (t-12).

Test: `engine/experiments/country_seasonality.py`.
- Universe: 20 iShares country ETFs, monthly, 1997-2026; signals start once 5 years of history exist.
- Signal: the mean return of the target calendar month over the prior 5-10 years.
- Portfolios: the top 4 minus the bottom 4, and the top 4 minus the equal-weight panel.

Each cell gives mean / median / mean without the best 5 months, and t; all in % per month.

| | all | <=2012 | 2013+ |
|---|---|---|---|
| classic, top4-bot4 | +0.00/+0.18/-0.15 t 0.0 | +0.17/+0.05/-0.16 t 0.6 | -0.13/+0.21/-0.35 t -0.5 |
| classic, top4-EW | +0.11/+0.04/+0.03 t 1.0 | +0.30/+0.47/+0.12 t 1.6 | -0.03/-0.00/-0.16 t -0.2 |
| front-run, top4-bot4 | +0.14/+0.21/-0.01 t 0.7 | +0.33/+0.38/+0.02 t 1.1 | -0.02/-0.02/-0.24 t -0.1 |
| front-run, top4-EW | +0.11/+0.07/+0.03 t 1.0 | +0.30/+0.06/+0.12 t 1.7 | -0.03/+0.07/-0.18 t -0.2 |

Verdict: refuted. Neither version is significant. The weak pre-2013 tilt (t 1.6-1.7) is gone in 2013+, and without its
5 best months every spread is about zero. This matches the stock-level result in return_seasonality. No trade.
