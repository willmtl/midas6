# IBIT call spreads after a perp funding washout (List 7 #3, 2026-12-23)

Script `engine/experiments/funding_washout.py`, raw `funding_washout.txt`. Data: Binance BTCUSDT daily funding (sum of 8h) and
spot close, cached `engine/.cache/crypto/` (copied from the stack_crypto_carry run); IBIT daily bars 2024-01-11+.

**Signal**: 3-day funding sum < 0 and below its trailing-365d 10th percentile at some point in the last 10 days, then the first day
BTC has made no new 20-day closing low for 3 days (a fresh low inside the window); 20-day cooldown. Entry next day's close.
21 events (14 IS 2020-23, 7 OOS 2024+).

| BTC fwd, median / hit | 5d | 10d | 20d |
|---|---|---|---|
| IS events (n14) | +3.0% / 57% | +2.0% / 57% | +2.2% / 64% |
| IS all days | +0.6% / 54% | +1.1% / 56% | +1.7% / 56% |
| IS trend-on days (close > 50d mean) | +1.1% / 58% | +1.8% / 60% | +2.7% / 58% |
| OOS events (n7) | +2.6% / 57% | +1.2% / 57% | **-2.1% / 43%** |
| OOS all days | +0.0% / 50% | +0.0% / 50% | -0.4% / 49% |

- IS edge sits in the tails. The two biggest events (2020-01-01 +24.6% and 2020-03-15 +34.7% at 20d) are the COVID-crash rebound and a pre-rally start.
  The p10 of events (-6.3% / -11.1%) is no better than all days. The plain trend rule beats the events at 20d.
- OOS: 20d median is negative and the hit rate is 43%. IBIT on the same 7 events: 20 sessions median -1.0%, 3 up of 7, range -17.1% to +16.0%.
- Signal with trend on: n 3, too few to read.
- **Verdict: fails on the underlying** (no IS edge over all days or the trend rule beyond 2020 tails, OOS reverses at 20d).
  Per the rule options were not priced; IBIT call spreads not tested.
- Unblock/next: none needed. A wider washout definition (e.g. funding z-score across exchanges, Coinglass aggregate) could be retried,
  but the Binance signal shows nothing to chase.
