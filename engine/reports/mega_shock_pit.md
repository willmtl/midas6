# mega_shock_followup without survivorship (2026-12-24)

Script: `engine/experiments/mega_shock_pit.py` (raw output: `mega_shock_pit.txt`). Same stock test as
mega_shock_followup part 1, but each month the universe is the top N stocks by mean dollar volume over the prior 63
sessions (Polygon whole-market grouped days, delisted names included, ETFs dropped by requiring EODHD earnings).
2017-01..2026-12, 201 names were ever in the top 50. Dollar volume is a size proxy (2021 meme names can enter).
Event t-stats are optimistic (10-day windows overlap).

Up >= 8% on earnings, stock minus QQQ over the next 10 sessions, minus the name's own mean excess:

| universe | n | x10 | t | -2022 x10 (t) | 2023+ x10 (t) | x20 (t) |
|---|---|---|---|---|---|---|
| original: today's 21 large caps, 2019+ | | +2.73 | 3.0 | both periods positive | | |
| PIT top 30 | 126 | +1.38 | 1.5 | +2.10 (1.8) | +0.87 (0.6) | +2.58 (2.0) |
| PIT top 50 | 191 | +1.38 | 2.0 | +1.22 (1.4) | +1.53 (1.4) | +2.29 (2.4) |

- Top 30: leave one name out drops t to 0.8 (without TSLA) to 1.5. TSLA alone gives +10.1 over 8 events.
- Placebo (top 30): earnings-day moves of +4-8% give x10 -1.74 (t -3.2). So the big beats are not simply a
  continuation of smaller ones.
- Book, top 30 (buy at the close, hold 10 days, equal weight), long minus QQQ: 17.9% CAGR, Sharpe 0.74, DD -34%,
  Omega 1.29, 8.5% with the best 3 months removed. 2023+: 17.6% CAGR, but -1.8% with the best 3 months removed.
- Book, top 50, long minus QQQ: 19.2% CAGR, Sharpe 0.80, Omega 1.25, 10.9% with the best 3 months removed.
  -2022: 7.1% CAGR (-1.4% with the best 3 months removed). 2023+: 40.1% (17.3%).
- Long only, top 50: 30.2% CAGR, Sharpe 1.02, DD -47%. QQQ buy and hold: 19.1%, Sharpe 0.87.

Verdict: **weakened, not adopted.** The effect roughly halves without survivorship (+2.7 to +1.4) and is no longer
significant in either period on its own. The book's excess over QQQ depends on a few months and on TSLA. The 20-day
excess (+2.3 to +2.6, t 2.0-2.4) is the strongest part that remains. It needs a test that does not overlap before
anyone trades on it.

## 20-day excess without overlap (2026-12-24)

Up-earnings events averaged within each non-overlapping 20-session calendar block; t is over blocks.

| universe | blocks | x20 mean | t | median | win | -2022 (t) | 2023+ (t) |
|---|---|---|---|---|---|---|---|
| PIT top 30 | 65 | +2.75 | 1.6 | +1.17 | 63% | +4.27 (1.5) | +1.37 (0.6) |
| PIT top 50 | 88 | +2.34 | 2.0 | +0.97 | 55% | +2.61 (1.8) | +2.02 (1.1) |

20-day hold book, long minus QQQ:
- Top 30: 23.5% CAGR, Sharpe 0.87, DD -38%, Omega 1.25. Without the best 3 months: 10.8%.
  2023+: 14.1% CAGR, Sharpe 0.57, and -1.3% without the best 3 months.
- Top 50: 14.6% CAGR, Sharpe 0.62, DD -55%, Omega 1.15. Without the best 3 months: 6.9%.
  -2022: 0.0% without the best 3 months.

The median is about half the mean, so a few big blocks carry it. 2023+ is not significant, and every book's excess
over QQQ disappears without its best 3 months in at least one period. **Lead closed: refuted after survivorship and
overlap.**
