# Idea 89: intraday option-volume bursts (2026-12-26)

**Verdict: BLOCKED.** There is no intraday option volume on disk.

- `engine/.cache/chain1m/QQQ` holds 1-minute NBBO quotes only: bid, ask and sizes, with no volume or trade count.
- `engine/.cache/opt_tq/QQQ` holds trades and quotes for single contracts (one strike per file, 2023+). It is not the whole chain, so a chain-wide 10-minute call/put volume z-score cannot be built from it.

Source needed: ThetaData option history, either 1-minute OHLC with volume or trades, for every QQQ strike and expiry with 0-14 DTE, 2020 onward. The key is options Pro, so this is fetchable through the bulk option OHLC endpoint, single thread. It is roughly 1500 sessions x the full chain, a multi-day fetch, so it is not quick. Once fetched, it should go into a new `engine/.cache/opt_vol1m/QQQ` directory and be added to cache_share DIRS.
