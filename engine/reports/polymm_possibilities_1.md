# polymm: five ways the winners might make money, tested (2026-12-26)

Data: 18.5 h recording (2026-12-24/25), 1,544 windows. All taker runs use the correct fee, 0.05 x p(1-p) per share
(docs.polymarket.com/trading/fees), fibre speed (lat 10 ms, Binance 50 ms ahead) plus Polymarket's 50 ms taker delay
unless "home". `polymm_taker_1.md` used a wrong fee curve; these numbers replace it.

| run | total | median window | without best 5% | first half | second half | 30 s markout | shares |
|---|---|---|---|---|---|---|---|
| taker, 2c edge (base) | -$22,763 | -$10.31 | -$51,777 | -$22,995 | +$233 | -0.5c | 1.63M |
| taker, 2c edge, trade to the end | -$22,741 | -$8.61 | -$51,743 | -$22,895 | +$153 | -0.5c | 1.63M |
| taker, last 60 s only | -$5,556 | $0 | -$17,861 | -$2,305 | -$3,252 | -4.6c | 186k |
| taker, last 60 s, 1c edge | -$6,036 | $0 | -$18,715 | -$2,348 | -$3,688 | -4.0c | 212k |
| taker, last 60 s, home speed | -$6,960 | $0 | -$16,421 | -$2,787 | -$4,173 | -5.5c | 164k |
| taker, last 30 s only | -$4,224 | $0 | -$5,769 | -$2,796 | -$1,429 | -13c | 48k |
| taker on Binance jumps >= 5 bp | +$415 | $0 | -$2,515 | -$28 | +$443 | +1.5c | 38k |
| taker on Binance jumps >= 10 bp | +$527 | $0 | -$531 | +$441 | +$87 | +4.3c | 8k |
| oracle: true outcome in last 60 s (upper bound) | +$40,199 | $0 | +$18,833 | +$22,498 | +$17,702 | +13.5c | 163k |
| oracle: true outcome in last 10 s (upper bound) | +$233 | $0 | $0 | +$149 | +$84 | | 1k |

## Findings
- Plain taking on our Binance fair value loses in every form. Last-seconds taking is worse per share (-4.6c to -13c markout): the book near the end already knows more than our Binance TWAP fair value.
- Jump taking (hit the book only right after a >= 5 or 10 bp Binance move) is the only small positive, +$0.4-0.5k, positive markout, but it goes negative without the best 5% of windows and is tiny (8-38k shares). Lead, not an edge yet: needs more days.
- Knowing the Chainlink outcome 60 s early would be worth +$40k in 18.5 h, still +$18.8k without the best 5%, positive in both halves. At 10 s early there is nothing left to take: the book is already at 0/1. So the money is in reading the settlement price stream (Chainlink BTC/USD, 60 s TWAP) better than Binance spot does, 10-60 s before the end. Whether Chainlink Data Streams can be read in time (and for free) is not checked.
- Rewards and rebates (possibility 5): rebate at most ~0.25c/share, the fibre-speed maker needs ~0.64c to break even on the median window. Not enough alone.

## How to read the settlement price (2026-12-26)
- The old public price socket (`wss://ws-live-data.polymarket.com`) now answers "Price topics moved to PolyBolt".
- PolyBolt `wss://ws-live-v2.polymarket.com/ws` streams `price.crypto` (provider `chainlink`/`binance`/`pyth`) and
  `price.crypto.twap` (`{"symbol":"btcusd","window_seconds":60,"provider":"chainlink"}`), the settlement number itself.
- Blocked: needs CLOB API credentials (Polymarket wallet) and, for Chainlink, a Data Streams key from app.chain.link
  ("Username"). Price/free tier of that key not checked. Next: record it beside Binance and measure how much better it
  predicts the outcome 10-60 s before the end than our Binance fair value.

## Mempool: does it carry the settlement price? (2026-12-26)
- Public RPCs do show pending transactions (publicnode and drpc, Ethereum and Polygon, websocket and filter);
  cloudflare-eth "Method not supported", polygon-rpc.com 401.
- Market btc-updown-5m 01:45-01:50 UTC 12-26: `resolutionSource` https://data.chain.link/streams/btc-usd-twap-60s-streams,
  `resolvedBy` 0x0A0a0A0A8B00C51b7D810501b03F230028C04a87 (proxy contract on Polygon).
- Its resolution transactions land 22 s and 28 s after the window end, as ERC-4337 bundles (`handleOps`, 0x765e827f),
  batching many markets. They carry only the outcome (payout vector), no BTC price and no Chainlink report.
- Verdict: the mempool shows the result a few seconds before it is on-chain, but already ~20 s after the window closed
  and after the book is at 0/1. No early price there. Only routes to the price before the end: Data Streams key, or
  rebuilding the exchange median ourselves.
