# SPX 0DTE "these calls doubled almost every time": 15-minute dip-then-1%-bounce bar (video uTqk4MPDiz8), 2026-12-23: REFUTED

**Claim:**
- Signal: a 15-minute SPX bar that dips at least 0.1% below its open, then closes at least 1% above its low.
- His count: in the next 45 minutes, SPX reached +0.3% or more (a "doubled" 0DTE call) on almost every one of the 24 hits.
- He measures the best price reached, never the exit, and has no control group.

**Our test (`engine/experiments/magic15.py`, `magic15.txt`):**
- SPY / QQQ / IWM 1m RTH bars 2020-2026, built into 15m bars.
- For each signal, over the next 3 bars:
  - MFE (best high);
  - MAE (worst low);
  - the 45-minute close-to-close return.
- Two comparison groups:
  - control: every other bar with a range of 1% or more (same volatility, any shape);
  - all bars.

| | n | MFE >= 0.3% | MAE <= -0.3% | ret45 mean / median | win |
|---|---|---|---|---|---|
| SPY signal | 139 | 62% | 65% | -0.004% / +0.07% | 55% |
| SPY control | 349 | 79% | 74% | +0.096% / +0.03% | 51% |
| QQQ signal | 179 | 69% | 64% | -0.037% / -0.01% | 50% |
| QQQ control | 588 | 77% | 73% | +0.109% / +0.10% | 55% |
| IWM signal OOS | 36 | 83% | 69% | -0.040% / +0.11% | 56% |

- Signals cluster in crashes: SPY had 97 of its 160 signals in 2020 (QQQ 94/205) and 23 in 2022.
- OOS 2024+ looks the same: SPY mean -0.03%, QQQ -0.10%.

## Verdict
- The "doubled every time" claim comes from measuring the best price reached right after a 1% bar.
- The same window just as often reaches -0.3% (MAE 64-69%), so a 0DTE put "doubles" as often.
- The signal is worse than a plain high-volatility bar, and its 45-minute return is about zero.
- No directional edge. Not adopted.
