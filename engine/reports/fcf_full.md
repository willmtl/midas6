# Free-cash-flow yield book, full test: not alpha, dropped (2026-12-25)

Script: `backend/fcf_full.py`, raw output `fcf_full.txt`. Earlier: `ey_explore.md`, `ey_explore_borrow.md`.
Correction to the earlier summaries: the 2.65 / 2.47 out-of-sample Sharpe was **p4 (live stack + MR/BTC/XLE/basket sleeves) + 0.5 FCF yield**. p4 alone is 2.55 / 2.37. The FCF book alone was about 0.1 out-of-sample.
Book: top 1000 by 60-day median dollar volume, price > $5, FCF yield = trailing 4-quarter FCF / market cap (repaired avail dates, as-traded price), quintile long/short, monthly, 10 bp a side, 0.5%/yr general-collateral borrow on shorts.
New here: history back to 2016 (core_candle starts 2015-11), so **2016-19 has never been looked at before**. Also legs, sector-neutral (SIC buckets, 80% coverage via the current SEC ticker map), size-neutral, positive-FCF-only, top 500, deciles, quintile ladder, tails.

## Results (Sharpe)
| book | all | new 2016-19 | seen 2020-23 | seen 2024+ |
|---|---|---|---|---|
| long/short quintiles | 0.43 | 0.73 | 0.60 | 0.09 |
| long minus universe | 0.20 | -0.11 | 0.43 | 0.07 |
| universe minus short | 0.47 | 1.05 | 0.54 | 0.06 |
| sector-neutral | 0.08 | -0.34 | 0.17 | 0.21 |
| size-neutral | 0.44 | 0.84 | 0.51 | 0.17 |
| positive FCF only | -0.02 | -0.46 | 0.21 | -0.09 |
| deciles | 0.60 | 1.04 | 0.61 | 0.35 |

- Quintile ladder, annual return vs universe: lowest FCF yield -7.3 / -7.0 / -1.6%; highest +0.2 / +5.6 / +1.4%. The middle quintiles are flat or out of order.
- Tails, monthly sum without the 5 best months: 2016-19 -1.3%, 2020-23 -9.9%, 2024+ -48.2%. Negative in every period.
- By year: 2020 -29%, 2025 -14%. Beta to SPY -0.23. Max drawdown -39%.

## Verdict: not alpha. Dropped as a standalone lead.
- All of the edge comes from the short side: cash-burning stocks lag. The cheap side barely beats the universe.
- Holding sectors neutral kills it (0.08; never-seen 2016-19 -0.34), so it is a sector bet: short cash burners such as biotech and unprofitable tech.
- Ranking only firms with positive FCF earns nothing.
- Without its 5 best months it loses money in every period, and the short-side edge has faded since 2024 (-1.6%/yr).
- The p4 blend gain (+0.1 Sharpe) is variance reduction from a negative-correlation, negative-beta sleeve, not return. No paper-trade setup was built.
