# polymm: Polymarket crypto up/down market making (research build)

Maker-only quoting on Polymarket's BTC/ETH/SOL/XRP "Up or Down" 5 min and 15 min markets, modelled on
the r/PredictionsMarkets thread in `engine/reports/polymarket_mm_thread.md`. Stdlib Python only: no pip.

| File | What |
|---|---|
| `ws.py` | minimal websocket client (stdlib) |
| `feeds.py` | market discovery (gamma API), Polymarket CLOB market channel, Binance bookTicker, official resolutions |
| `record.py` | writes every event to `data/YYYY-MM-DD.jsonl.gz` |
| `mm.py` | order book, Binance spot + EWMA vol, fair value, quoter, queue-aware simulated exchange, engine |
| `backtest.py` | replays recorded days, prints the report (window PnL tails and halves, markouts, queue and expiry splits) |
| `run_live.py` | same engine on live feeds: paper fills by default, real orders with `--live` |
| `test_mm.py` | `python3 -m unittest test_mm` |

## Steps
1. **Record 2-4 weeks**: `python3 record.py` (about 1.5 MB/min for all 16 markets, about 2 GB/day).
   As a stack service: `deck-stack up polymm-recorder` (in `docker-compose.yml`).
2. **Backtest**: `python3 backtest.py data/*.jsonl.gz [--assets btc] [--half_spread 0.03 --requote_ticks 3 ...]`.
   Every `Params` field in `mm.py` is a flag. Pick parameters on the first half of the days, judge on the second.
3. **Paper on live feeds**: `python3 run_live.py` writes `paper/fills.jsonl` and `paper/windows.jsonl`.
4. **Live, only after 2 and 3 both show an edge**: see below.

## Model
- **Resolution**: Up if the Chainlink 60 s TWAP at the end >= the 60 s TWAP at the start. Binance mid stands
  in for Chainlink, and the start TWAP is assumed to cover the 60 s before the start. The backtest prints
  how often this stand-in matches the official outcome. If it's well below 100%, fix `fair_up` first.
- **Fair value**: P(final TWAP >= start TWAP), normal in log price, EWMA per-second variance (half-life
  `vol_halflife_s`); in the last 60 s the already-observed part of the end TWAP is fixed.
- **Quotes**: reservation price = fair value - `skew` x inventory / `max_inv`; bid/ask at +/- `half_spread`,
  never closer than `min_edge` to fair value, never crossing (post-only). Size shrinks on the side that adds
  risk. A resting order is kept unless the target moved `requote_ticks` (keeps queue place).
  `step_ahead_queue` improves one tick when too much size waits at our price.
- **Simulated fills**: we join behind all size at our price after `lat_ms`; trades at our price eat the queue
  ahead first; cancels are assumed to come from behind us; a trade through our price fills us first.
  Our orders do not change anyone else's behaviour, so results at large size are optimistic.
- **Prices are in Up terms**: the Down book is the mirror (Down bid at x = Up ask at 1 - x). Negative
  inventory means holding Down.

## Not code (needed before going live)
- **Access**: international Polymarket geoblocks several countries. Check yours. Servers next to the
  matching engine (AWS London) need KYC with Polymarket support; Dublin otherwise (about 10 ms worse).
- **Wallet**: Polygon wallet with USDC, Polymarket proxy wallet (`POLYMM_FUNDER`), private key (`POLYMM_PK`).
- **Latency**: the OP gets Binance from Tokyo over private fiber (about 70 ms, about $350/month); top makers cancel
  in about 70 ms total. From a normal server this build is slower than both. `--bn_lead_ms` in the backtest
  estimates what a faster feed would be worth before paying for one.
- **Rust**: deferred on purpose; port the engine only if paper results show an edge that latency is eating.

## Live mode (untested)
`python3 run_live.py --live --max_loss 50 --size 5` with `POLYMM_PK` and `POLYMM_FUNDER` set and
`py-clob-client` installed. Security-scan that package before installing it (repo rule). It sends GTC
limit orders, polls fills each second, cancels everything on exit or when open PnL passes `-max_loss`.
It has never placed a real order: start with the minimum size. Winning shares must be redeemed
after resolution (not automated).
