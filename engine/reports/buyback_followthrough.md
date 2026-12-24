# Buyback follow-through and opportunistic announcements: refuted (2026-12-24)

Hook follow-up to `buyback_tradable_search.md`: "score companies on whether they complete announced programs". Program
completion data is not on disk; proxy = shares actually retired before the announcement (point-in-time panel row, latest
formation date before the filing). Events: 1,309 8-K "new share/stock repurchase program" filings 2016-10..2026-11 with a
panel row (one per ticker per 90 days). Book: `activist_13d.run` (buy the next open, all / small, hold 5/21/63, 2017-2020
ranks, 2021+ checks). SPY 2021+: CAGR 12.0%, Sharpe 0.75. Code `engine/experiments/buyback_followthrough.py`, raw
`buyback_followthrough.txt`.

| subset | n | best IS cell (Sharpe) | its 2021+ Sharpe | all/63 IS | all/63 2021+ |
|---|---|---|---|---|---|
| proven buyer (share change < -2%) | 388 | small/63 -0.10 | 0.50 | -0.00 | 0.50 |
| talker (share change >= 0) | 469 | small/21 0.53 | 0.07 | 0.45 | 0.43 |
| proven + buyback cash >= 3% of mcap | 245 | small/63 0.96 (n 46) | 0.51 | 0.21 | 0.65 |
| announced after a 63-session fall > 15% | 170 | all/63 0.70 | 0.78 | 0.70 | 0.78 |
| announced after a 63-session rise > 15% | 226 | small/21 1.06 | -0.13 | 0.83 | 0.18 |

- Follow-through is backwards in-sample: proven buyers do worse than talkers. No cell beats SPY 2021+.
- Opportunistic (after a fall): all/63 holds 2021+ (11% CAGR, Sharpe 0.78, DD -14%), i.e. SPY-like. In-sample it matches the
  after-a-rise group (0.70 vs 0.83), so the in-sample number is just 2017-2020 market beta, not a fall effect. Not an edge.
- Verdict: refuted. Still untested: authorization $ as % of market cap (needs 8-K body text; efts cache holds metadata only).
