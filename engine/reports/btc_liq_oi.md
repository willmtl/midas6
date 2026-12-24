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

## The user's rule: OI back down to a previous level, then stable, then buy
Reset = OI <= its level L days ago and >= X% under its 30-day max. Then wait (up to 30 days) until the last S days of OI sit within a 5% range; buy at that close, hold H days. Grid X 10/20%, L 30/90, S 3/7, H 20/40.

| cell (S = 7 stable days) | n | in market | IS 2020-23 | OOS 2024+ |
|---|---|---|---|---|
| X10% L30 H20 | 35 | 30% | 16.1/0.75/-25.4 | 23.9/0.95/-22.7 |
| X10% L30 H40 | 24 | 41% | 12.6/0.54/-29.5 | 20.1/0.77/-29.7 |
| X10% L90 H20 | 31 | 27% | 17.3/0.83/-25.4 | 25.1/1.00/-20.2 |
| X10% L90 H40 | 22 | 38% | 26.0/1.00/-26.5 | 17.4/0.70/-29.7 |
| X20% L30 / L90, H20 / H40 | 9-14 | 11-19% | 6.5-15.6 / 0.43-0.80 | 0.7-8.8 / 0.13-0.58 |
| BTC 20d trend (reference) | | 51% | 62.0/1.29/-55.8 | 15.4/0.61/-32.8 |

- With S = 3 (no real stabilisation) the cells are worse OOS (X10% L30 S3 H20: -0.9/0.19/-58.3): the "stabilise" step is what works.
- X10% with S7 holds up in all four L/H cells OOS (Sharpe 0.70-1.00, above BTC 20d trend 0.61) with drawdowns about -20 to -30% vs -32.8%. IS it trails the trend (2020-21 bull run). X20% is too rare.
- Correlation with BTC 20d trend (daily) 0.30.

Overlay on the base (X10% L30 S7 H20 picked after seeing OOS: snooped):

| mix | IS | OOS |
|---|---|---|
| base | 52.5/2.58/-6.6 | 41.6/2.03/-8.8 |
| + btc 20d trend 0.05 | 57.2/2.71/-6.6 | 42.5/2.05/-8.5 |
| + reset 0.05 | 53.5/2.61/-6.7 | 42.9/2.05/-8.5 |
| + reset 0.10 | 54.4/2.63/-7.1 | 44.2/2.06/-9.0 |
| + btc trend 0.05 + reset 0.05 | 58.2/2.74/-6.7 | 43.8/2.06/-8.9 |

Verdict: the reset-then-stable rule is a better standalone BTC timer than the trend OOS, but in the portfolio both add only +0.02-0.03 Sharpe. Trend 0.05 + reset 0.05 (0.10 BTC, cover 2.13x after a -20% QQQ gap) is the candidate.

## Tradability check (2026-12-23, `swing_wheel/btc_oi_reset_tradable.py`)
X10% S7, 10 bp a side, entry 0/1/2 days after the signal (OOS CAGR/Sharpe/maxDD):
- L30 H20: no cost 23.9/0.95/-22.7; 10 bp 22.2/0.89/-23.0; 1 day late 19.9/0.83/-25.9; 2 days late 13.7/0.63/-26.6. OOS years 2024 +20%, 2025 +24%, 2026 +22% (10 bp).
- L90 H40: 1 day late 19.7/0.75/-28.0; 2 days late 17.4/0.68/-30.2. OOS years +28% / +6% / +16%.
Costs are minor (~6 trades/yr). One day late still beats BTC 20d trend OOS (0.61); two days late is down to the trend. Signal: Bybit public OI API, daily at 00:00 UTC; trade spot BTC or IBIT at the next US open (about 1 day late).
