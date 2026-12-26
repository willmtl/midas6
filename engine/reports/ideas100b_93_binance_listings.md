# Binance new-listing drift, spot buy-only (12-25 #93)

Script: `engine/experiments/ideas100b/n93_listings.py`; raw output `ideas100b_93_binance_listings.txt`.
Baseline (main strategy): 67.3% CAGR / 2.97 Sharpe / -12.5% DD; OOS 2024+ 55.3% / 2.80. Not tested as an overlay (stand-alone trades lose).

Data: `binance_listings/listings.parquet` ('Will List' / 'Binance Lists' spot announcements) and the new `binance_listings/klines1h.parquet`
(1h klines from 24 h before to ~8 days after each announcement, USDT pair else BTC pair; 78,100 rows). 355 priced events 2017-12..2026-12
(340 new tokens, 15 already trading). Coinbase listings: no data, not tested.
**Survivorship:** pairs delisted since are missing, which flatters the results. They are still negative.

| # | idea | verdict | key numbers |
|---|---|---|---|
| 12-25 #93 | buy a new Binance spot listing at the first hourly close, hold 1h / 24h / 7d | REFUTED | IS (2017-23) n 280: 1h median -1.3%, 24h -5.7%, 7d -12.6% (hit 27%, ex best 10 mean -14.1%). OOS (2024+) n 72: 1h -0.3%, 24h -4.8%, 7d -14.2% (hit 28%, mean -2.6%, ex best 10 -17.9%). vs BTC: 7d IS -18.4%, OOS -10.0%. Every year 2018-2026 has a negative 7-day median (-6.1% to -27.9%) |

## Notes
- New listings drift *down* after the first traded hour; the pop is in the opening hour itself, before a buy-only entry can fill.
- Tokens already trading elsewhere and newly listed on Binance (n 15, all before 2024) are worse: 7d median -27.9%.
- The mean of the 7-day OOS is near flat only because of a few big winners (ex best 10 events -17.9%).
- The opposite trade would be a short, which we do not do. No buy-only version found.

## Method
- Entry = close of the first 1h bar that opens at or after the announcement (median wait 4.4 h, the time until trading starts).
- Exits at the close of the bar 1, 24, 168 bars later (gaps over 5% of the window dropped); 0.1% per side.
- Excess vs BTC uses EODHD 1h BTC (from 2020-10) for USDT pairs; BTC pairs are already BTC-relative.
- IS = announcements to 2023, OOS = 2024+.
