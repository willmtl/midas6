# BTC year-end range contracts vs Deribit option-implied odds (2026-12-24)

Question: buy two adjacent BTC range contracts (45,000–49,999.99 YES + 50,000–54,999.99 YES, resolving Jan 1 2027 00:00 ET) to bet BTC stays in 45k–55k?

Inputs (~15:30 UTC): BTC spot 49,317 (IBKR Paxos), Deribit index 49,369, 1JAN27 forward 49,364, T = 7.56 days.
Deribit 1JAN27 mark IV by strike: 40k 86.2, 45k 65.5, 50k 56.7, 55k 59.2, 60k 70.5 (35k extrapolated ~110). 1-sd move to expiry: ±8.2% (±4,028).
P(S > K) = N(d2) at each strike's own IV (no skew-slope term, so rough).

| Bucket | Options-implied | Market "Chance Yes" |
|---|---|---|
| 35k–40k | 3.3% | 2.1% |
| 40k–45k | 12.4% | 12% |
| 45k–50k | 40.4% | 37% |
| 50k–55k | 32.7% | 31% |
| 55k–60k | 7.1% | 10% |
| **45k–55k** | **73.0%** | **68%** |

Finding: the range pair looks ~5 points cheap vs options, before spread; 55k–60k looks rich. The edge is small and inside the model error (skew term ignored, Chance Yes may be last/mid, not the ask). Pair payoff: +0.32 win / −0.68 loss per $0.68; options still give ~27% chance of a full loss. IV prices the odds; it cannot keep BTC in the range.

Open: real YES asks for each bucket (the market is not the IBKR ForecastEx `YXHBT` max-price series; that one only has 100k+ strikes), repeat with the skew-correct digital (call-spread) price, and a paper-traded record before any size.

## Kalshi order book (same day)

The market is Kalshi `KXBTCY-27JAN0100` ("BTC price on Jan 1, 2027", closes 2027-01-01T05:00Z; also listed in IBKR as `KXBTCY`). Public API `markets/<ticker>/orderbook` returns bids only (`orderbook_fp.yes_dollars` / `no_dollars`); YES ask = 1 − best NO bid.

| Bucket | Best YES ask (size) | Avg fill, 1,000 | Options | Edge before fee |
|---|---|---|---|---|
| 45k–50k | 0.389 (12) | 0.397 | 40.4% | ~+0.7¢ |
| 50k–55k | 0.270 (3,630) | 0.270 | 32.7% | ~+5.7¢ |
| 55k–60k NO | 0.900 (56) | 0.903 | 0.929 | ~+2.6¢ |

Pair at 1,000 each: 0.667 vs 73.1% → +6.4¢, minus taker fee (0.07·P·(1−P)) ≈ 3.1¢ → ~+3¢ (~5%), within model error. 45k–50k leg is thin and fair; 50k–55k YES is the only leg with edge after fee (~+4.3¢). Sum of best YES asks across all buckets ≈ 1.006: no buy-all arbitrage.
