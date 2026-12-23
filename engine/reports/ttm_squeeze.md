# TTM Squeeze fire on Nasdaq (video su8HzOOiPr0, "TTM Squeeze Trade Setup in Nasdaq (with 20 Year Backtest)"), 2026-12-23: REFUTED

**Rules used.** The transcript was blocked by YouTube (HTTP 429, repeated retries), so the video's exact variant is unverified. This test uses John Carter's standard definition:
- The squeeze is on while Bollinger(20, 2) is inside Keltner(20, 1.5 ATR).
- It "fires" on the first day it turns off.
- Trade at the close in the direction of Carter's momentum histogram.
- Exit when the histogram turns against the trade, or after 20 days.
- Costs 1 bp a side.

**Data and method (`engine/experiments/ttm_squeeze.py`, `ttm_squeeze.txt`):**
- QQQ / SPY / IWM adjusted, 2000-2026.
- Squeeze held for at least 1 or 5 days before the fire.
- Control: random entries with the same direction and hold length.

| | n | win | mean / median | t | 2000-19 / 2020-23 / OOS 2024+ mean |
|---|---|---|---|---|---|
| QQQ >= 1d | 140 | 34% | -0.80% / -0.83% | -3.71 | -0.89 / +0.06 / -1.12% |
| QQQ >= 5d | 67 | 43% | -0.42% / -0.72% | -1.23 | -0.57 / +1.15 / -0.86% |
| SPY >= 1d | 142 | 38% | -0.27% / -0.33% | -1.51 | -0.32 / +0.08 / ... |
| IWM >= 5d | 69 | 39% | +0.22% / -0.49% | +0.47 | top 5% of trades +41% vs rest -26% |

- Random-day controls with the same direction and hold average -0.07% to +0.01%.
- Both the long side and the short side lose on QQQ and SPY.
- The one positive row is IWM's 5-day-squeeze version. It is entirely its top 5% of trades; the rest sum to -26%.

## Verdict
- Trading the squeeze release in the momentum direction loses money on the indices, out of sample included.
- After a squeeze fires, QQQ moves *against* the histogram: short-term index momentum mean-reverts, the same effect as RSI2 and deep pullback.
- Not adopted.
- Lead, not tested as a strategy: fading the QQQ fire (t +3.7 mirrored, OOS 12 trades). It is the same dip/rip reversion our wheel already harvests, so a direct test would likely overlap the core like deep pullback did.
