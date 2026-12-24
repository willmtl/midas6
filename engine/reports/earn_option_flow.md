# Trade-signed option flow before earnings (ThetaData Pro trade_quote)

Status: refuted (2026-12-24), all four variants (day E only, day E plus the 4 days before, each for all expiries and for expiries <= 30 days).

## Question
Does net buying of calls minus net buying of puts just before an earnings report predict the stock's reaction? This retests round 30's
signed-flow streams (OOS -0.69 to 0.30), which used the daily close-vs-mid proxy, with real trade-level signing.

## Data
- `backend/earn_flow_fetch.py`: ThetaData `option_history_trade_quote` (every option trade with the NBBO at that moment), whole chain per name-day,
  ~4 s per name-day. Direct login before every call, because another client on the key kept kicking the shared terminal.
- 30 large option names (AAPL MSFT NVDA AMZN GOOGL META TSLA NFLX AMD AVGO ORCL CRM ADBE INTC MU QCOM JPM BAC GS WMT COST HD DIS NKE BA PYPL
  UBER SBUX CAT XOM): today's names, so survivorship-biased. META options as FB before 2022-06-09.
- 800 events, 2020-01 to 2026-12, EODHD earnings with known BeforeMarket/AfterMarket timing.
- Entry day E = report day - 1 (BeforeMarket) or report day (AfterMarket). Reaction = close(E) to close(E+1), excess vs SPY, minus 20 bp per round trip.
- Quote rule: trade above mid = buy, below = sell, at mid = unsigned (no tick rule). Bid > 0 and ask > bid only.

## Method (fixed before looking)
Signal = (call buy - call sell - put buy + put sell) / total signed premium, in $ premium. "1d" = day E up to 15:45; "1d30" = same, expiries <= 30 days. "5d" / "5d30" = days E-4..E-1 whole plus day E up to 15:45.
Long above the IS (2020-2023) top-tercile cut, short below the bottom-tercile cut. OOS = 2024+.

## Result: day E only (all 800 events)

| Signal | Period | n | Rank IC | Trades | Median | Win | Mean | Mean w/o top 5 | Long median | Short median |
|---|---|---|---|---|---|---|---|---|---|---|
| 1d | IS | 458 | -0.048 | 306 | -0.99% | 44% | -0.78% | -1.10% | -1.21% | -0.75% |
| 1d | OOS | 342 | +0.059 | 212 | +0.39% | 53% | +0.48% | -0.04% | -0.70% | +1.39% |
| 1d30 | IS | 458 | -0.069 | 306 | -0.98% | 44% | -0.81% | -1.14% | -1.58% | +0.23% |
| 1d30 | OOS | 342 | -0.005 | 253 | -0.23% | 48% | +0.32% | -0.12% | -1.02% | +0.54% |

By year (1d, mean / median %): 2020 +0.31/-0.54, 2021 -1.48/-2.12, 2022 -0.89/-1.36, 2023 -1.20/-0.71, 2024 -0.36/-0.41, 2025 -0.68/-0.11, 2026 +2.23/+1.34.

Verdict: refuted. Rank IC is about 0 and flips sign from IS to OOS. The OOS mean of +0.48% disappears without the 5 biggest trades (-0.04%),
and the long side loses in both periods. The contrarian reading (fade the flow) works IS but loses OOS. Five of 7 years are negative.

## Result: 5-day window (all 800 events)

| Signal | Period | n | Rank IC | Trades | Median | Win | Mean | Mean w/o top 5 | Long median | Short median |
|---|---|---|---|---|---|---|---|---|---|---|
| 5d | IS | 458 | -0.041 | 306 | -0.98% | 45% | -0.79% | -1.13% | -1.21% | -0.37% |
| 5d | OOS | 342 | -0.020 | 233 | -0.23% | 48% | -0.50% | -0.90% | -0.98% | +0.45% |
| 5d30 | IS | 458 | +0.001 | 306 | -0.66% | 45% | -0.32% | -0.71% | -1.00% | -0.49% |
| 5d30 | OOS | 342 | -0.048 | 226 | -0.71% | 46% | -0.28% | -0.77% | -1.22% | +0.56% |

By year (mean / median %):
- 1d30: 2020 -0.30/-0.89, 2021 -1.31/-1.26, 2022 -1.74/-1.64, 2023 +0.07/-0.20, 2024 -0.14/+0.27, 2025 -0.05/-0.11, 2026 +1.08/-0.76
- 5d: 2020 +0.48/-0.01, 2021 -1.55/-1.38, 2022 -1.75/-1.35, 2023 -0.16/+0.43, 2024 -0.73/-0.97, 2025 -1.57/-0.82, 2026 +0.73/+0.75
- 5d30: 2020 +1.02/+0.25, 2021 -1.03/-1.28, 2022 +0.15/+0.35, 2023 -1.43/-0.89, 2024 +0.26/+0.21, 2025 -1.87/-0.83, 2026 +0.55/-0.74

## Check: is "fade heavy call buying" a signal?
The long leg (top tercile of call buying) loses in all 8 signal x period cells. Against the base rate it is not a signal: the median excess
reaction over all events is already negative (-0.63% IS, -0.83% OOS; earnings reactions are right-skewed, so the median sits below zero).
Top-tercile medians: 1d -1.01 IS / -0.50 OOS, 5d -1.01 / -0.78, 5d30 -0.80 / -1.02, i.e. at the base rate, and in 1d OOS above it.
Shorting the top tercile alone: win 53-63%, but mean without the 5 biggest wins -0.40 / -1.21 (1d), -0.33 / +0.01 (5d), -0.75 / +0.78 (5d30).
Only two of six cells are positive after removing big wins (+0.01 and +0.78, both OOS), and IS is negative in all three.

## Verdict
Refuted. Rank IC lies between -0.07 and +0.06 for every variant and period, with no consistent sign. Every OOS mean without the top 5 is negative.
The losing long leg is the negative median of earnings reactions, not the flow. Real trade-level signing does no better than round 30's close-vs-mid proxy.
Data (4,000 name-days in `backend/_eflow/`, gitignored) can be reused for other per-day option-flow questions on these 30 names.
