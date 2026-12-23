# "Big candle" 4-hour BTC trend strategy (video y5giX413R4Q, Kushal Jain), 2026-12-23: REFUTED out of sample

**Claim:** TradingView backtest of 2500% with 19% DD; last year +200% with 47% DD.

**Rules:**
- A 4h candle with a 1-3% body is a signal: green means long, red means short.
- Enter half size at the next open. The stop goes at the candle's opposite extreme.
- Half of each half exits at 4R.
- A later >1% candle in the trade's direction trails the stop to its extreme. A second signal candle adds the other half.
- The trade exits on the stop or on an opposite signal, which also flips the position.

**Our test (`engine/experiments/btc_big4h.py`, `btc_big4h.txt`):**
- Data: EODHD 1h bars resampled to UTC 4h, 2020-10 to 2026-12 (the Polygon key has no crypto access, 403).
- Sizing: fixed notional, 1x when fully loaded.
- Costs: 5 bp and 10 bp a side.

| | B&H Sh / DD | 5 bp CAGR / Sh / DD | 10 bp CAGR / Sh / DD |
|---|---|---|---|
| BTC all | 0.65 / -77% | +35% / 1.09 / -27% | +16% / 0.61 / -41% |
| BTC IS 2020-23 | 0.89 | +76% / 1.76 / -24% | +48% / 1.26 / -29% |
| BTC OOS 2024+ | 0.31 | +2% / 0.21 / -27% | -11% / -0.27 / -40% |
| ETH all | 0.64 / -81% | +43% / 1.09 / -29% | +17% / 0.58 / -39% |
| ETH IS 2020-23 | 1.04 | +72% / 1.46 / -20% | |
| ETH OOS 2024+ | 0.13 | +19% / 0.64 / -29% | -3% / 0.09 / -39% |

**Trades and tails (no-average-verdicts):**
- BTC trades (5 bp): 1388 trades, win rate 28%, median -0.60%, mean +0.16%.
  - The top 5% of trades sum to +508%; the other 95% sum to -290%.
  - Longs +149%, shorts +69%.
  - Sum by year: 2021 +67%, 2022 +61%, 2023 +48%, then 2024 -1%, 2025 +9%, 2026 +8%.
- ETH: the same shape. The top 5% of trades sum to +733%, the rest to -463%.

## Verdict
- It is a classic trend follower: it lives on a few large trend trades.
- It worked in the 2020-23 crypto trend years. Since 2024 BTC is Sh 0.21 at 5 bp and negative at 10 bp; ETH is 0.64 at 5 bp and about 0 at 10 bp.
- The edge is roughly the size of the cost: about 140 round trips a year at 4h frequency.
- We cannot reproduce 2500% / 19% DD. Our best whole-window DD is -27% at 1x.
- Not adopted. A crypto stream with an OOS Sharpe of about 0.2-0.6 before realistic slippage would not lift the mix (3.0).

## Caveats
- EODHD hourly crypto starts 2020-10, so 2017-2019 is untested.
- The source's exchange and candle timezone are unknown.
- Fixed notional, no compounding.
