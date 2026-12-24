# etf_creation_follow: sector-ETF creations with muted price response (idea batch 3 #4)

Script: `engine/experiments/etf_creation_follow.py`; raw output `engine/reports/etf_creation_follow.txt`.

## Data
Daily shares outstanding is available: Polygon dated ticker details (`/v3/reference/tickers/{tk}?date=`) field
`share_class_shares_outstanding` changes day to day with creations and redemptions (checked XLK, XLE in March 2022).
EODHD gives 'NA' and yfinance is empty for ETFs (see `backend/fetch_etf_flows.py`). The `core.ETFFlow` table in the
stack is empty, so the series was fetched fresh into the engine cache (`etf_shares/{tk}_{year}`), 20 ETFs, 2019-2026.

## Test
- Flow f = shares_t / shares_{t-1} - 1; z = f / trailing 60-session std. Heavy creation: z >= 2 (3.4% of days).
- Muted: |ETF return t-2 to t| <= its trailing 250-session median.
- Count for day t is published after the close, so entry is the close of t+1. Outcome: ETF minus SPY, 5/10/20 sessions.
- Control: ordinary-flow days (|z| < 1) in the same ETF, price-response tercile and volume-ratio tercile.

## Result (excess over SPY, bp; 549 heavy-muted days, 506 independent clusters)
| horizon | median | mean | win | IS mean | OOS mean | ex-top5% mean | minus matched cell: mean / median / t |
|---|---|---|---|---|---|---|---|
| 5 | +17 | +34 | 52% | +34 | +35 | -2 | +32 / +15 / 2.7 |
| 10 | +7 | +27 | 51% | +25 | +30 | -20 | +23 / +6 / 1.4 |
| 20 | -51 | +7 | 46% | +21 | -10 | -65 | +3 / -52 / 0.1 |

- Heavy creation without the muted filter: 5d IS +1, OOS +29; 20d median -37. Heavy redemption: no reversal either way.
- By ETF (20d): SMH +493, GDX +204, XOP +146, XRT +125 carry the mean; 13 of 20 ETFs are negative.

## Verdict: refuted for call spreads
A small 5-session drift (median +15 bp over the matched control, same sign IS and OOS) exists, but taking out the top
5% of events turns the mean negative, and by 20 sessions the median is -51 bp. 15 bp over a week is far below what a
sector call spread's spread and theta cost, so options were not priced. Not adopted.
