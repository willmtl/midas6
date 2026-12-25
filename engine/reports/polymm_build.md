# polymm build + first smoke backtest (2026-12-24)

Built polymm/ (see polymm/README.md): recorder, fair value, quoter, queue-aware paper exchange, backtest report, live runner (paper default; real orders untested). Recorder ran about 12 min (15:41-15:53 UTC, all 16 BTC/ETH/SOL/XRP 5m/15m markets, ~1.5 MB/min).

Smoke backtest, default params, full output below. **Not a result**: 12 windows, 9 officially resolved; total driven by one ETH 5m window (without the best 5%: -$9.36). Purpose: proves the pipeline runs end to end.

```
# polymm backtest

Params: half_spread=0.02, skew=0.03, size=50.0, max_inv=500.0, requote_ticks=2, step_ahead_queue=0, min_edge=0.005, stop_before_end_s=10.0, lat_ms=150, bn_lead_ms=0, vol_halflife_s=300.0, rebate_per_share=0.0

## Windows
- settled: 12 (9 on official resolution)
- total PnL $+96.09; median window $+0.00; p10 $+0.00; p90 $+22.83
- windows positive: 25%; best 5% of windows = $+105.45 of the total
- total without the best 5%: $-9.36
- first half: 6 windows, total $+0.00, median $+0.00
- second half: 6 windows, total $+96.09, median $+3.91

| market | windows | total | median | positive |
|---|---|---|---|---|
| btc 15m | 1 | +0.00 | +0.00 | 0% |
| btc 5m | 2 | -40.00 | -20.00 | 0% |
| eth 15m | 1 | +0.00 | +0.00 | 0% |
| eth 5m | 2 | +105.45 | +52.73 | 50% |
| sol 15m | 1 | +0.00 | +0.00 | 0% |
| sol 5m | 2 | +22.83 | +11.42 | 50% |
| xrp 15m | 1 | +0.00 | +0.00 | 0% |
| xrp 5m | 2 | +7.81 | +3.91 | 50% |

Binance-TWAP stand-in matches the official outcome in 1/1 windows.

## Fills
- 565 fills, 5583 shares
- markout 5 s per share: median -0.0070, p10 -0.0650, p90 +0.0650, against us 63%
- markout 30 s per share: median -0.0085, p10 -0.2150, p90 +0.1550, against us 53%
- markout 60 s per share: median +0.0550, p10 -0.3575, p90 +0.2400, against us 42%

By queue ahead when we joined (shares):

| bucket | fills | shares | median edge/sh | median 30 s markout/sh | $ at 30 s |
|---|---|---|---|---|---|
| 0 | 227 | 2298 | +0.0408 | -0.0085 | -8.32 |
| 1-500 | 199 | 1499 | +0.0388 | -0.0150 | -13.37 |
| 500-2000 | 73 | 972 | +0.0122 | +0.0550 | +38.31 |
| > 2000 | 66 | 814 | +0.0366 | -0.0085 | -12.28 |

By time to expiry (s):

| bucket | fills | shares | median edge/sh | median 30 s markout/sh | $ at 30 s |
|---|---|---|---|---|---|
| > 600 | 83 | 827 | +0.0488 | -0.0150 | +9.78 |
| 120-600 | 444 | 4201 | +0.0371 | -0.0050 | -1.84 |
| 30-120 | 38 | 554 | -0.0100 | -0.0085 | -3.59 |
| < 30 | 0 | 0 | +nan | +nan | +0.00 |
```

## Historical data (checked 2026-12-24)
- **Order book history: none.** CLOB `GET /book?token_id=` and the market WebSocket give current state only. Polymarket has no bulk download; Goldsky / Dune / Allium have on-chain trades, not books. So the queue-aware backtest needs our own recording.
- **Trades: yes.** `GET https://data-api.polymarket.com/v2/trades?condition=<conditionId>&limit=1000`, then `cursor=pagination.next_cursor` until null. On-chain fills, 1 s block timestamps, fixed 3-year window; `start`/`end` work only with `user`. `taker_only=false` adds maker rows. A BTC 5m window from 2026-12-17 returned 500+ trades.
- **Prices: yes, coarse.** `GET /v2/prices-history?token_id=&start=&end=&bucket_seconds=60`. 1-minute bars kept at least 7 days, 5-minute at least 60 days; ranges at most 15 days.
- Retired: `data-api.polymarket.com/trades` (v1) and `clob.polymarket.com/prices-history`.
- A trade-only backtest (we fill when a trade prints through our price) is possible from history now, but it can't see queue position or cancels, so it overstates fills. Use it as a quick screen; the recording gives the verdict.

## Latency from here (measured 2026-12-25)
Full HTTPS request including the TLS handshake, from this container through Cloudflare's Montreal (YUL) edge: clob.polymarket.com 190-230 ms, api.binance.com 220-250 ms, fapi.binance.com (perps) 230-260 ms. The origin server locations sit behind Cloudflare, so these are unmeasured. Measure from a VPS before choosing a region. The backtest's `lat_ms=150` is optimistic for this setup.
- Where the servers are (DNS checked against AWS ip-ranges.json, 2026-12-25): stream.binance.com and fstream.binance.com resolve to AWS EC2 ap-northeast-1 (Tokyo) directly. api.binance.com sits behind CloudFront, and so does Polymarket's market websocket. clob.polymarket.com is behind Cloudflare. Polymarket's origin is hidden; the Reddit thread says AWS London (eu-west-2), with Tokyo to London about 70 ms on private fibre. Unverified: compare the round trip from Tokyo and London servers before renting one.

## Infrastructure and market rules found on the web (2026-12-25, vendor and blog claims, unverified)
- Polymarket CLOB origin is AWS London (eu-west-2) according to several sources (Polymarket docs reportedly, Glassnode's latency monitor). UK IPs cannot trade, so bots run in Dublin (eu-west-1) or Amsterdam. One test of plain HTTPS requests: median time to first byte about 6 ms from Amsterdam, 19 ms from London, 110 ms from US-East. KYC'd traders can reportedly colocate.
- Polymarket adds a taker delay: 250 ms on some up/down markets, 50 ms on the 5m/15m crypto ones. Taker fees peak at 50/50 and fund maker rebates. The backtest models neither: takers are instant and `rebate_per_share=0`. Both favour makers, so the sweep (polymm_sweep_1.md) is pessimistic on those two points.
- Tokyo to London Binance feeds: CryptoStruct over fibre (about 69 ms one way, sold by the UTC day) and over BSO microwave (about 66 ms, 13 USDT-M perpetuals top of book, in production 2026-11, from 299 EUR per market per 24 h pass). Avelacom with AWS Direct Connect: Tokyo-London round trip 140 ms vs 210 ms over VPC peering.
- The thread's "~$750/month costs" is the poster's total running cost; the thread does not say what the fibre feed cost.

## Latency floor and a closer price source (idea, 2026-12-25, untested)
- Tokyo-London is about 9,560 km along the great circle. Light in vacuum needs about 32 ms one way; fibre on that line needs about 48 ms. Real cables take longer paths, so about 69 ms over fibre and 66 ms over microwave is close to what exists today. Arctic cables are planned but not built.
- Idea: use a price source closer to London instead of a faster Binance feed. Deribit (BTC/ETH perpetuals, reportedly in Equinix LD4 London) is about 1 ms away. Coinbase (AWS us-east-1) is about 30-40 ms away. Test: record a Deribit or Coinbase feed and measure how often it moves before Binance's arrival at our server, and before Polymarket's book.
