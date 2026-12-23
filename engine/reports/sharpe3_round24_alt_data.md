# Sharpe-3 round 24: insider buys, news sentiment, analyst-surprise drift, pre-FOMC drift (refuted)

- Data (EODHD, EODHD_API_KEY), fetch `backend/sharpe3_alt_fetch.py` → `backend/_alt/`:
  - insider.parquet: 157,419 open-market purchases (Form 4 code P), every US filer, 2020-01..2026-12-11. One 1000-row page per day; 30 busy days hit the cap and may miss some buys.
  - sentiment.parquet: daily news sentiment (count, normalized), 481 of the 500 most traded DB names, 483k rows.
  - earnings.parquet: 11,122 earnings reports for 419 names, with report date, before/after market, and consensus surprise %.
- Signals in `backend/sharpe3_alt.py` → `_eq_alt.csv`; p4 blend in `sharpe3.py` round 24. Universe: top 1000 by 60-day dollar volume, price > $5. 10 bp per side on stock turnover; signals dated d trade at the close of d+1.
  - insider any buy: purchases ≥ $25k, hold 60 sessions, minus the equal-weight universe. 13,750 events, about 44 names held.
  - insider cluster: the same, but ≥ 2 insiders of the firm within 30 days. 4,606 events, about 12 names held.
  - sentiment 5d weekly / 1d daily: quintile long/short on the count-weighted sentiment.
  - analyst surprise drift: quintile long/short on the consensus surprise %, from the first close after the report, for 60 sessions.
  - pre-FOMC SPY: long from the prior close to 14:00 on the 56 scheduled FOMC days (1-minute bars), 1 bp per side.
- Results (stream vol-scaled to 10%; IS 2020-03-03..2022, OOS 2023+; k picked on IS from 0/.25/.5/1):

| stream | gross IS | gross OOS | net IS | net OOS | corr p4 | IS-picked k | p4 OOS |
|---|---|---|---|---|---|---|---|
| insider any buy | long leg +4.9%/yr vs universe +24.5%/yr (spread S −0.66, all) | | −1.60 | −1.46 | 0.10 | 0 | 2.53 |
| insider cluster | long +6.0%/yr vs +24.5%/yr (spread S −0.60) | | −0.73 | −0.95 | 0.08 | 0 | 2.53 |
| sentiment 5d weekly | 0.05 | 0.10 | −1.08 | −1.29 | −0.17 | 0 | 2.53 |
| sentiment 1d daily | −0.15 | 0.09 | −3.61 | −6.56 | −0.14 | 0 | 2.53 |
| analyst surprise drift | 0.29 | 0.29 | −0.81 | −1.20 | 0.07 | 0 | 2.53 |
| pre-FOMC SPY | | | 1.21 | 0.40 | 0.11 | .5 | 2.54 (minus 10 best days 2.09) |

- Pre-FOMC by year: 2020 1.46, 2021 −0.88, 2022 1.97, 2023 0.24, 2024 0.92, 2025 0.52, 2026 −0.90. The drift was strong in 2022 and faded after.
- Insider buyers in 2020-26 picked stocks that lagged the market by about 19 points a year (insiders buy after falls). Sentiment and the analyst surprise carry no edge even before costs. Verdict: all refuted. Best result unchanged: p4 + .5 earnings yield, OOS 2.62.
