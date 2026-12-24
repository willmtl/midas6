**Verdict: refuted.** None of the precision filters (part a), intraday breakout entries (part b) or call structures after confirmation (part c) gives a positive median trade, IS 2020-23 or OOS 2024+. The daily borrow snapshot (part d) works.

Script: `engine/experiments/squeeze_entry2.py` (steps `daily`, `intraday`, `options`, `report`). Full output: `squeeze_entry2.txt`. Rows: `squeeze_entry2_filter_grid.csv`, `squeeze_entry2_filter_rows.csv`, `squeeze_entry2_intraday_grid.csv`, `squeeze_entry2_intraday_rows.csv`.
Method: each configuration is picked by the IS mean after dropping the top 5% of trades, with at least 20 IS trades (40 for part b). Both stocks traded at 15:50, using the round-1 exit family.

## (a) Precision filters before the round-1 trigger

| filter | IS n | IS median | IS win | OOS n | OOS median | OOS win | OOS worst | top-100 IS configs with OOS median > 0 |
|---|---|---|---|---|---|---|---|---|
| none | 32 | -8.5% | 41% | 27 | -8.5% | 15% | -9.8% | 2% |
| shares < 10M | 22 | -0.5% | 50% | 27 | -20.5% | 33% | -21.6% | 0% |
| shares < 25M | 23 | +16.5% | 65% | 24 | -11.3% | 33% | -22.6% | 1% |
| shares < 50M | 32 | +6.0% | 56% | 19 | -2.8% | 42% | -21.5% | 4% |
| SI rising | 33 | -8.5% | 33% | 23 | -8.5% | 26% | -9.5% | 4% |
| FTD rising | 23 | +5.1% | 65% | 10 | -1.1% | 50% | -21.5% | 10% |
| Reg SHO list | no config with 20 IS trades | | | | | | | |
| Reg SHO + FTD rising | no config with 20 IS trades | | | | | | | |

- The low-float filters (under 25M and 50M shares) and FTD rising lift the IS median above zero, but each one flips negative OOS. This is an overfit pattern.
- FTD rising comes closest (OOS median -1.1%), but it has only 10 OOS trades, which is too few to act on.
- Trade frequency is 0.4 to 1.0 per month.

## (b) Intraday entry (5m bars, watchlist name-days)

There were 15,658 name-days, 26,427 triggers and 864 configurations.
IS pick: top-5 watchlist, last 5 sessions, 30-minute opening-range breakout, intraday relative volume ≥ 3, stop -12%, trail 25%, target 30%, time limit 5 sessions.

| split | n | /mo | median | win | ex-top-5% mean | worst | best |
|---|---|---|---|---|---|---|---|
| IS 2020-23 | 277 | 5.4 | -4.2% | 41% | -0.72% | -31.0% | +46.7% |
| OOS 2024+ | 168 | 4.9 | -6.9% | 38% | -2.86% | -50.1% | +29.5% |

- No configuration has a positive IS median.
- Among the top 100 IS configurations, none has a positive OOS median; the best OOS median is -1.8%.
- It does catch some real squeezes (BBBY 2022-08-02 and 2022-08-16 each gave +30%), but false breakouts outnumber them.

## (c) Call structures after confirmation: refuted

- 799 confirmations (456 daily, 343 intraday); 565 priced. Skipped: 80 no options, 40 no 15:50 chain, 77 no exit quote, 36 no exit, 1 no spot.
- Buy at the 15:50 ask, sell at the bid. Long ATM call or ATM/+20%/+30% call spread, first expiry >= 7d or >= 14d, exit at 2x, after 5 or after 10 sessions: 48 configs. Debit median 7-13% of spot.
- Every config loses: IS median -45% to -100%, OOS median -57% to -100%, win rate 12-30%, mean without the top 5% -35% to -81%, every sum negative.
- Best: intraday long call >= 14d, exit after 5 sessions: IS median -45.3% (n184), OOS -61.4% (n116), win 21%. Rare outliers (best +3,102% IS, +1,333% OOS) do not pay for the rest.
- Full table: `squeeze_entry2.txt` section (c); rows in `squeeze_entry2_options_rows.csv`.

## (e) Other side after confirmation: bear call spreads and long puts (log 192): refuted

- Same confirmations and cached 15:50 chains as (c); 695 priced. Bear call spread: sell the lower strike at the bid, buy the upper at the ask, buy back at the ask/bid after 5 or 10 sessions or settle at expiry; return on max risk (width minus credit). Long ATM put: ask in, bid out. Step `sell`; table in `squeeze_entry2_sell.txt`, rows in `squeeze_entry2_sell_rows.csv`.
- Bear call spreads held to expiry are the only trades in the whole squeeze series with a positive median in both halves: +4% to +11% of max risk, win 57-82%. But every sum is negative: the squeezes that keep going lose the full max risk (1% worst -100%), and they outweigh the small credits.
- Closest to break-even: daily bear call spread +20%/+40%, first expiry >= 7d, held to expiry: IS median +6.4% win 81% sum -2.5 (n170), OOS median +4.2% win 80% sum -1.1 (n70).
- Exits after 5 or 10 sessions are worse (medians -12% to 0%): the call premium stays rich while the squeeze is live.
- Long ATM puts lose: median -48% to -99% (premium 10-15% of spot).

## (f) Bullish premium selling after confirmation: bull put spreads and covered calls (log 194): refuted

- Same confirmations and chains, step `sell`. Bull put spread: sell the upper put at the bid, buy the lower at the ask (ATM/-20%, -20%/-40%), return on max risk. Covered call: stock at the 15:50 price plus 0.5% round trip, call (ATM or +20%) sold at the bid, bought back at the ask or settled at expiry.
- Held to expiry, the -20%/-40% bull put spreads have positive medians in both halves (+2% to +5%, win 61-70%) but every sum is negative (IS -8 to -16, OOS -4 to -7): crashes after the squeeze take the full max risk.
- Best covered call: daily, ATM, first expiry >= 14d, held to expiry: IS median +2.6% win 54% sum -5.4 (n259), OOS median +3.1% win 56% sum -0.8 (n130), worst -60% to -71%. Near break-even, not an edge.
- Exits after 5 or 10 sessions are worse for both (bull put medians -27% to 0%).

## (d) Borrow snapshot

`engine/experiments/borrow_snapshot.py` saves `engine/.cache/borrow/YYYYMMDD.parquet` from `auditor_scan.ibkr_borrow()`. The first snapshot, `20261223.parquet`, has 20,280 rows, 20,120 of them with a fee. It is not scheduled.

## Limits

- SEC shares outstanding is a float proxy, covering 79% of triggers.
- FINRA short interest lags by about 2 weeks.
- Reg SHO and FTD data are sparse, so few trades pass those filters.
- 5m bars are Polygon bars: no fills or slippage modelled beyond the 15:50 price and the stop prices.
- OOS sample sizes are small (10 to 27 trades) for part (a).
