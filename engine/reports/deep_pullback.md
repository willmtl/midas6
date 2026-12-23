# QuantifiedStrategies "deep pullback" (video eV8YhMUpk3Q), 2026-12-23: REPLICATED on SPY, NOT ADOPTED (no lift to our mix)

**Claim (SPY, about 30 years):**
- 128 trades, win rate 78%, PF 3.0, mean +0.8% per trade.
- CAGR 3% at 5% exposure, max DD 14%.

**Rules:**
- Buy at the close when all three hold:
  - the close is the lowest close of the last 15 sessions;
  - today's 1-day return is the lowest of the last 10;
  - the close is above SMA200.
- Sell at the close when the close is above yesterday's high.

**Our test (`engine/experiments/deep_pullback.py`, `deep_pullback_mix.py`, `deep_pullback.txt`):**
- SPY/QQQ/IWM/DIA adjusted, 2000-2026, 1 bp a side, plus a looser 10-day-low version.

| SPY 15d | n | win | PF | CAGR | Sh | DD | exposure |
|---|---|---|---|---|---|---|---|
| all 2000-26 | 103 | 76% | 2.8 | 2.4% | 0.50 (B&H 0.40) | -14.1% | 6% |
| IS 2020-23 | 13 | 77% | 3.2 | 2.8% | 0.62 | -8.1% | 3% |
| OOS 2024+ | 16 | | | | 0.97 | | |

- SPY replicates the claim almost exactly. The top 5% of trades = 28% of the total, so the gains are broad-based rather than a few tails.
- QQQ 15d: Sh 0.42 all, OOS 0.09 (16 trades, PF 1.1). QQQ 10d: Sh 0.51, OOS 0.46.
- IWM 15d: Sh 0.29.
- DIA is weak, and its top 5% of trades = 66-91% of the total.

**As a stream on our full mix** (60.0 / 3.02 / -9.7; IS 3.30, OOS 2.61), margin-charged like the other outside streams:

| added | all | IS | OOS |
|---|---|---|---|
| SPY +0.1 | 60.1/3.01/-9.9 | 3.31 | 2.58 |
| SPY +0.3 | 60.2/2.99/-10.3 | 3.31 | 2.53 |
| QQQ +0.1 | 59.8/2.99/-9.9 | 3.30 | 2.55 |
| QQQ +0.3 | 59.3/2.93/-10.3 | 3.29 | 2.41 |

- Correlation with the mix is +0.11. On in-trade days it is +0.45, because it buys the same dips our wheel already sells puts into.
- It never lands on the mix's top-1% days.

## Verdict
- A real, modest, broad-based edge on SPY that holds OOS.
- It lowers the mix Sharpe at every weight and in OOS, and adds DD.
- Its return arrives on the same sell-off days where the core already carries risk.
- Not adopted.
