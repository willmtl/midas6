# Trade-signed option flow before earnings (ThetaData Pro trade_quote)

Status: day-before-earnings signal refuted (2026-12-24). The 5-day-window signal is pending; the fetch is still running.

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
Signal = (call buy - call sell - put buy + put sell) / total signed premium, in $ premium. "1d" = day E up to 15:45; "1d30" = same, expiries <= 30 days.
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

## Pending
`5d` and `5d30` (days E-4..E-1 plus day E up to 15:45) once the fetch finishes; rerun `backend/earn_flow_test.py`.
