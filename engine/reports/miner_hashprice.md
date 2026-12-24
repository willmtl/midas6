# Miner hashprice vs power cost: miners vs BTC at matched beta (List 12 #96, 2026-12-24)

Script `engine/experiments/list12_btc/miner_hashprice.py` (raw `miner.txt`). Data:
- Coin Metrics community `cm_btc.parquet`: IssTotUSD, FeeTotNtv, PriceUSD, HashRate (from `onchain_btc/fetch_a.py`).
- FRED APU000072610: US average electricity price, monthly, lagged to mid next month.
- yfinance MARA, RIOT, CLSK, BTC-USD.

**Signal**:
- Hashprice = (issuance + fees in USD) / hash rate.
- Margin proxy = hashprice / electricity price, 7d mean.
- Signal = 30d log change of the margin proxy, lagged one day, in its top or bottom 20%. Thresholds are expanding
  quantiles, so there is no look-ahead.

**Outcome**: the miner basket (equal weight) 20d log return minus trailing-120d beta × BTC 20d return. This is the
beta-matched miner spread. IBIT is used as the BTC leg, with BTC-USD standing in before 2024.

**Result (residual 20d, median; n = non-overlapping 20d samples)**:
| | IS 2019-23 | OOS 2024+ |
|---|---|---|
| margin rising fast (top 20%) | -0.041 (win 42%, n 15) | -0.078 (win 37%, n 5) |
| margin falling fast (bottom 20%) | **+0.075** (win 62%, n 9) | **-0.035** |
| other days | -0.060 | -0.025 |

- The bottom-20% leg (long miners after a margin squeeze) carried the IS edge, and it flipped sign OOS.
- The top-20% leg stays below "other" in both halves (IS -0.041 vs -0.060 is actually above "other"; OOS -0.078 vs -0.025 is
  below). It has no consistent sign against the baseline and only 5 independent OOS samples.
- Tails are huge: residual p10/p90 is about ±0.3 to ±0.4 in 20 days. The basket idiosyncratic risk (AI-hosting pivots,
  dilution) swamps the margin signal.

**Verdict**: **Refuted**. The margin squeeze leg flips IS→OOS, and the margin-rising leg is not distinguishable from
ordinary days. Not tested: realized per-miner power contracts (not public daily), CIFR/HUT (short histories).
