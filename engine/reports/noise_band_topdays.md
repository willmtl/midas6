# Noise-band momentum: can its best days be spotted in advance? No (2026-12-24)

Script: `engine/experiments/noise_band_topdays.py`. Raw output: `noise_band_topdays.txt`.
Rule: paper rules, hourly checks, 0.3 bp a side (real IBKR quote cost, `noise_band_paper.md`). Polygon QQQ 1m bars 2020-2026-11.
Baseline Sharpe: all 1.43, IS 2020-23 1.59, OOS 2024+ 1.22. Sum 87%, without the top 5 days 66%, without the top 10% of traded days -125%: the top 10% hold 243% of the sum.
Features known by the first check (10:00): overnight gap and 10:00 move in band units, band width vs its 1-year median, prior VIX close,
5-day / 60-day realized vol, prior day's rule return, prior day's QQQ move in band units, FOMC / CPI / payrolls day, weekday.

## The best days
Top 10: 2025-04-09 (tariff pause, +8.6%), 2020-09-03, 2020-03-26, 2025-10-10, 2026-11-20, 2026-11-05, 2022-03-07, 2026-06-05 (payrolls), 2022-11-30, 2022-05-05.
They are trend days: QQQ breaks the band and keeps going to the close. Mostly news-driven and unscheduled; only 1 of 10 is an FOMC / CPI / payrolls day.

## What marks them (share of days in the bucket that are top-10% days; base about 10%)
- 10:00 move in band units, top 2 quintiles: IS 17-22%, OOS 12-13%. The strongest marker, about 2x the base in-sample, 1.4x out-of-sample.
- Band wide vs its 1-year median, top quintile: IS 19%, OOS 9%. Prior VIX in the top 2 quintiles: IS 14-18%, OOS 13-22%.
- Thursday / Friday: IS 15-16%, OOS 10-11%. Event days: no better than other days (10% IS, 13% OOS).
- Prior day's QQQ move very large (top quintile): the rule loses (IS -6.9 bp, OOS -6.0 bp a day). That is the one bucket that is bad in both periods.

## Trading only on the marked days (14 filters, top or bottom 2 quintiles of one feature, cut on IS)
| filter | days traded | IS Sharpe | OOS Sharpe | OOS sum without top 5 |
|---|---|---|---|---|
| no filter | 100% | 1.59 | 1.22 | 10.6% |
| after a losing day (IS-best) | 74% | 2.27 | 1.16 | 8.1% |
| prior day's QQQ move small (bottom 40%) | 42% | 1.46 | 1.25 | 6.3% |
| wide band (top 40%) | 37% | 1.43 | 1.15 | 6.8% |
| strong 10:00 move (top 40%) | 40% | 1.40 | 0.95 | 3.2% |
| non-event days | 89% | 1.55 | 0.99 | 3.9% |

The IS-best filter loses out-of-sample (1.16 vs 1.22). Only 1 of 14 filters beats no filter out-of-sample, and only by 0.03, which is within noise for 14 tries.

## Verdict: refuted. The best days cannot be picked in advance; take every signal.
The markers enrich the best days by at most 2x, and the same days also hold the rule's worst whipsaws, so filtering drops as much gain as loss.
The rule is a long-volatility payoff: many small losses and a few large trend days. Its big days are the strategy, not noise around it. Judge it by whether it stays positive over many months, not on any one day.
Possible later test: skip the day after a very large QQQ move (the one bucket bad in both periods). It was not picked here because it was not the IS-best filter.
