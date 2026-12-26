# Cap-weighted % of the market shorted (FINRA short interest)

Script `engine/experiments/market_short_interest.py`; output `market_short_interest.txt`, daily series `market_short_interest_rows.csv`.

Data: FINRA consolidated short interest (free API, 216 settlement dates 2017-12-29..2026-12, cached `engine/.cache/finra/short_interest/`), usable 8 business days after settlement. Shares outstanding from SEC dei (10-day lag) x previous close = market cap. Universe = IBorrowDesk stress universe (close >= $5, 20-session $ volume >= $5M) with short interest known: ~2,176 names/day, 2018-07..2026-12.

## The number
- cap-weighted % shorted = sum(short shares x price) / sum(market cap)
- median 1.41% since 2018; latest (2026-12-24) **1.95%, z +0.59**
- equal-weight median name % shorted: median 3.02%, latest 4.95% (z +0.96)
- corr of z with IBorrowDesk borrow-stress z: 0.15 (cap-weighted), -0.02 (median): a different thing.

## Test: ETF 20-session dip + z above IS 80th pct, hold 20 sessions (median per trade, placebo = circular shift)

| signal | IWM | QQQ | SPY |
|---|---|---|---|
| dip alone | +0.86 (51) | +1.62 (50) | +1.52 (57) |
| cap-weighted % shorted high | +1.11 (22), placebo 17% | +1.41 (23), 79% | +1.52 (27), 55% |
| median % shorted high | +0.90 (23), 27% | +1.51 (26), 65% | +1.52 (25), 48% |
| IBorrowDesk htb share high (same window) | +3.39 (13), 5.7% | see txt, 2.3% range | +4.16 (16), 2.3% |

Low-z versions: no edge (median low on IWM -3.93, n 10, placebo 99.7%).

## Verdict
% of the market shorted, cap-weighted or not, adds nothing over the dip alone. Short interest is a slow, half-monthly stock of positions; the IBorrowDesk fee >= 5% share (borrow stress) stays the useful market signal. Not used.
