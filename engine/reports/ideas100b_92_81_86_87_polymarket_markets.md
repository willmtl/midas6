# Polymarket market-structure ideas (12-25 #92, 12-26 #81 #86 #87)

Script: `engine/experiments/ideas100b/n_pm_markets.py` (helpers `pmh.py`); raw output `ideas100b_92_81_86_87_polymarket_markets.txt`.
Baseline (main strategy, unlevered idle-capital-to-stack mix): 67.3% CAGR / 2.97 Sharpe / -12.5% DD; IS 2020-23 77.4% / 3.10; OOS 2024+ 55.3% / 2.80; ex top 10 days 55.0% / 2.71.
These are stand-alone prediction-market bets (not stack overlays); judged per contract and per event, by year, with the best events removed. Cost 1c per contract.

Data: `polymarket_hist/` (markets with 12-hour price history, 2023-2026; selected by final volume >= $250k, Fed markets >= $10k) and
the new `polymarket_hist/earnings_prices.parquet` (499 earnings "beat" market tokens, 11,655 points). IS = markets ending 2024 or earlier, OOS = 2025+.

**Selection bias (affects #92 and #81):** the price-history sample was chosen by *final* volume. Upsets attract volume, so markets where a
favourite lost (or a longshot won) are over-represented. This pushes #92 down and #81 up. An unbiased test needs every market >= $10k
in a category (not a tiny fetch, not done).

| # | idea | verdict | key numbers |
|---|---|---|---|
| 12-25 #92 | buy 90-98c favourites in the last 48 h | REFUTED | n 1,501; won 92.2% vs 95.9c paid, edge -3.65c; IS (to 2024) n 244 +0.13c; OOS 2025+ n 1,257 -4.39c (t -5.6); every price band negative; crypto -6.65c; one loss costs about 26 wins |
| 12-26 #81 | buy 10-40c YES in categories that resolve YES more often than priced | LEAD (sports only), not tradable yet | IS (to 2024): no category qualifies. Picked on 2025 (economy, politics, sports), tested 2026: n 312 edge +6.59c, ex best 10 events +12.4%. Sports 2025 +7.26c (n 194, ex best 10 +1.2%), 2026 +9.03c (n 255, ex best 10 +15.1%); politics 2026 -3.4c, economy 2026 -6.0c. Selection bias above probably explains most of it |
| 12-26 #86 | late momentum: 15c+ move in the last 72 h, continue or revert | REFUTED | move from end-72h to end-24h: continue edge -1.63c (2024 -1.3, 2025 -2.75, 2026 +0.68); revert -0.37c (2025 +0.75, 2026 -2.68); per event ex best 10 negative both ways |
| 12-26 #87 | earnings "beat" markets vs option-implied move; buy the cheaper side | REFUTED | 497 markets; P(beat) calibrated (0.8-1.0 beat 88%, 0.6-0.8 70%, 0.4-0.6 60%, 0.2-0.4 36%). Stock move, high vs low P(beat): H1 median +0.39% vs -0.47%, H2 -0.47% vs -0.88% (hit 0.50 vs 0.47). Debit spreads (n 16/21, options for only ~49 of 313 tickers): cheaper-side choice median -79.2% H1 / -74.5% H2; implied move median 6.5% vs realised 5.2% |

## Notes per idea
- **#92**: the favourite-longshot bias does not pay on Polymarket at the end of a market. OOS the favourites lose more often than priced
  in every 90-98c band. Selection bias works against it, but even the IS year is only +0.13c, less than the 1c cost.
- **#81**: walk-forward category pick (use the past year's per-category edge, trade the next year). Sports is positive in both 2025 and 2026
  and stays positive without the best 10 events, but the sample is biased toward upsets. Next step (needs a fetch): all sports markets
  >= $10k volume with price history, then rerun. Until then: lead, no money.
- **#86**: no momentum or reversal edge after costs; signs flip by year.
- **#87**: Polymarket P(beat) is well calibrated, so a cheap side is rare. Bull call or bear put debit spreads (buy 0.50-delta, sell 0.25-delta,
  15:50 quotes, nearest expiry after the report) lose most of the debit either way: always bull call -50.9% H1 / -96.7% H2,
  always bear put -43.9% / +33.5%. Option sample too small for anything else.

## Method
- Prices: the 12-hour price point at or before the decision time (stale after 36 h dropped). Outcome from the resolved outcome prices.
- Return per contract = (payout - price - 1c) / price; per event = mean over the event's contracts; "ex best 10 events" drops the 10 best events.
- #87 dates parsed from the market slug (YYYY-MM-DD and MM-DD-YYYY); stock move = close before the report to close after.
