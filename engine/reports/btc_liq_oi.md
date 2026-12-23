# BTC after a liquidation flush, bought when open interest is back (2026-12-23) — REFUTED

Script: `swing_wheel/btc_liq_oi.py`, output `.cache/btc_liq_oi.txt`, data `.cache/bybit_btc_oi.parquet` (Bybit BTCUSDT perp daily OI in coins + close, 2020-08-05 to 2026-12-23).
Flush = OI falls >= X% in 3 days while price falls >= Y%. Entry: first close where OI is back at its pre-flush 3-day max (within 60 days); hold H days; cash otherwise.
Grid X 10/15/20%, Y 5/10%, H 10/20/40, plus "buy right after the flush". CAGR/Sharpe/maxDD on calendar days.

| stream | all | IS 2020-23 | OOS 2024+ |
|---|---|---|---|
| BTC buy and hold | 24.2/0.66/-76.7 | 45.7/0.91/-76.7 | 3.4/0.31/-65.4 |
| BTC 20d trend | 38.3/1.02/-55.8 | 62.0/1.29/-55.8 | 15.4/0.61/-32.8 |
| flush 10%/5% H20, OI back (17 flushes) | 6.3/0.36/-57.1 | 8.7/0.41/-57.1 | 3.6/0.52/-5.4 |
| flush 15%/5% H20, OI back (8) | 9.4/0.59/-22.3 | 18.4/0.80/-22.3 | no trade |
| flush 20%/5% H40, OI back (6) | 14.1/0.79/-32.9 | 28.0/1.08/-32.9 | no trade |
| flush 20%/5% H40, buy right after | 13.9/0.64/-30.4 | 34.9/1.09/-26.4 | -6.2/-0.39/-27.9 |

Overlay on the base (excess Sharpe; base OOS 41.6/2.03/-8.8, base + btc 20d trend 0.05 OOS 42.5/2.05/-8.5):

| overlay | IS | OOS |
|---|---|---|
| flush 10%/5% H20 0.05 | 53.3/2.57/-8.1 | 41.4/2.02/-9.0 |
| flush 15%/5% H20 0.05 | 53.6/2.61/-7.0 | 41.2/2.01/-9.0 |
| flush 10%/10% H20 0.05 | 52.5/2.54/-8.1 | 41.2/2.01/-9.0 |
| flush 15%/10% H40 0.05 | 53.4/2.58/-8.1 | 41.2/2.01/-9.0 |
| any cell at 0.10 | 52.4-54.7 / 2.49-2.63 | 40.8-41.3 / 1.99-2.01 |

- Only 5-17 flushes in 6.4 years. Since 2024 OI rarely got back to its pre-flush level within 60 days, so most cells never trade OOS.
- No cell beats BTC 20d trend alone or as an overlay; every overlay is at or below the base OOS.
- Shortcut: Bybit OI only (no Binance / CME, no real liquidation feed); the overlay charges bills on cash days, as the BTC 20d trend overlay does.
