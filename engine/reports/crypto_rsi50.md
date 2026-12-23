# RSI-50 momentum on 4h crypto (video jvKNDZ0ucSA, "I Backtested RSI Trading Strategy for 6 Years (6,047% Return)"), 2026-12-23: PARTLY REPLICATES, NOT ADOPTED

**Claim:** Freqtrade on Binance spot, 8 large caps, 2020-05..2026-03, 4h bars: +6047%, max DD 18.5%, 855 trades, vs the market +1656%.

**Rules (long only, as stated):**
- Filter: close > EMA200.
- Entry A: RSI(14) crosses above its EMA(9) while that EMA > 50.
- Entry B: RSI went above 56, then pulls back into 44-55 while the RSI EMA > 50.
- Exit: EMA20 crosses below EMA50, or a stop 1.5 ATR(14) below the entry.

**Our test (`engine/experiments/crypto_rsi50.py`, `crypto_rsi50.txt`):**
- BTC ETH BNB SOL XRP ADA DOGE AVAX, EODHD 1h resampled to 4h, 2020-10..2026-12.
- Signal at the close, fill at the next open; stop intrabar.
- Equal 1/8 notional per coin. Fees 0.10% and 0.05% a side.

| fee 0.10% | system Sh | system DD | B&H Sh | B&H DD |
|---|---|---|---|---|
| all | +1.17 (+2618%) | -61% | +0.85 (+766%) | -79% |
| IS 2020-23 | +1.52 | -61% | +1.38 | -79% |
| OOS 2024+ | +0.63 (+65%) | -54% | +0.18 (-23%) | -76% |
| 2026 | -0.53 | -16% | -1.04 | -62% |

- 813 trades: win 19%, mean +4.44%, median -2.62%.
- By year: 2020 +14%, 2021 +287%, 2022 -25%, 2023 +101%, 2024 +101%, 2025 -17%, 2026 -10%.
- OOS per coin: 6 of 8 positive (AVAX -57%, ADA -15%).

## Tails (no-average-verdicts)
- The top 5% of trades sum to +4588%; the other 95% sum to -981%.
- It is a trend-follower: many small stopped losses, paid for by a few long runs (2021, 2023-24).
- Without those runs it loses. The 2025-26 chop shows it: -17% and -10%.

## Verdict
- The rules do beat equal-weight buy & hold on a risk-adjusted basis, both IS and OOS (OOS Sh 0.63 vs 0.18). The trend filter mostly avoids the bear legs.
- The claim does not replicate: our drawdown is -61%, not 18.5%. Our total is +2618%, not +6047%.
- The 8 coins were picked in hindsight as survivors, so IS is optimistic.
- Not adopted. OOS Sh 0.63 with a -54% drawdown is far below our wheel (mix Sh 3.0). Crypto is also outside the stack's instruments.

## Caveats
- EODHD starts 2020-10 (SOL 2021-12, AVAX 2021-01), not 2020-05, so we miss part of the 2020-21 bull run he counts.
- Not compounded within a trade, and the stop fills at the stop or the open gap. Freqtrade fill details may differ.
