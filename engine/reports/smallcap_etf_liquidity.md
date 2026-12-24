# Small-cap ETF option liquidity (2026-12-24)

Question (user: "try everything that worked before but on small cap, especially bio"): are IWM, XBI, IBB, IWC options liquid
enough to trade the live stack's options techniques (wheel, held-shares bull put spread, weekly double calendar, monthly
protective put spread)? Code: `engine/experiments/smallcap/etf_liquidity.py`. 15:50 NBBO on one session per quarter
(10th of Feb/May/Aug/Nov, 2020-2026), median relative spread (ask - bid) / mid of puts and calls 3-6% OTM (~0.15-0.20
delta) at the expiry nearest 7 and 30 days.

| ETF | 7d rel. spread | 7d $ spread | 7d mid | 30d rel. spread | 30d $ spread | listed expirations |
|---|---|---|---|---|---|---|
| QQQ (live) | 8.8% | 0.03 | 0.32 | 3.5% | 0.155 | 32 |
| IWM | 9.4% | 0.03 | 0.25 | 2.8% | 0.07 | 30.5 |
| XBI | 15.7% | 0.085 | 0.38 | 15.4% | 0.31 | 15 |
| IBB | 46.4% | 0.10 | 0.35 | 20.8% | 0.35 | 11.5 |
| IWC | 130% | 0.46 | 0.58 | 91% | 1.15 | 4 |

Relative spread at 7d by year (median of the 4 sample days):

| ETF | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|
| QQQ | 10.2% | 12.7% | 8.9% | 8.6% | 7.2% | 8.6% | 5.1% |
| IWM | 5.8% | 6.6% | 7.8% | 13.0% | 6.4% | 11.7% | 11.8% |
| XBI | 19.1% | 14.0% | 11.1% | 13.9% | 16.2% | 39.3% | 47.1% |
| IBB | 55.2% | 21.3% | 29.1% | 45.0% | 66.7% | 54.5% | 111.5% |
| IWC | 130% | 44% | 174% | 133% | 140% | n/a | n/a |

Verdict:
- IWM: as liquid as QQQ (30d legs tighter). Tradable.
- XBI: about 2x QQQ at 7d and 4x at 30d, and worse since 2025 (39-47% at 7d). Tradable only with fills near mid; the
  tests price fills at mid / 25% / half / natural to show how much of the edge the spread eats.
- IBB and IWC: BLOCKED. Spreads are 20-130% of mid and few expirations are listed (IWC has no weeklies). No backtest:
  any edge would go to the spread. Not fetched.
