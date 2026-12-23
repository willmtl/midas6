# 3 consecutive down days, hold 5 days (Quantified Strategies, audited in video SCSrFjp2ks4), 2026-12-23: REPLICATES, NOT ADOPTED

**Rules:**
- Buy at the close after 3 consecutive down closes; sell at the close 5 trading days later.
- Variant: only when the close is above its SMA200.
- 1 bp a side.

**Our test (`engine/experiments/three_down.py`, `three_down_mix.py`, `three_down.txt`):**
- SPY/QQQ/IWM, adjusted daily bars 2000-2026.

| SMA200 filter | n | mean/trade | Sh all | 2000-19 | IS 2020-23 | OOS 2024+ | DD |
|---|---|---|---|---|---|---|---|
| SPY | 217 | +0.46% | +0.61 | +0.47 | +1.08 | +0.85 | -9.8% |
| QQQ | 209 | +0.62% | +0.51 | +0.46 | +0.56 | +0.84 | -20.7% |
| IWM | 197 | +0.60% | +0.60 | +0.45 | +0.62 | +1.48 | -18.4% |

- A random 5-day hold makes +0.15% (SPY) to +0.21% (QQQ). The signal adds about +0.3-0.4% per trade.
- Without the filter, Sharpe is similar (0.51-0.53), but DD is -24% to -35% and the worst trade is -12% to -21%.

## Tails (no-average-verdicts)
- The filtered rows have a positive body. SPY: top 5% of trades +42.5% vs the rest +57.1%. QQQ: +71.6% vs +58.2%. IWM: +59.6% vs +59.1%.
- So the profit is not just a few outliers. It is the known short-term mean-reversion effect.

## Full mix (stack_gex_all mix, Sh 3.02, OOS 2.61)
- Added at 0.1-0.3: Sh 3.01-3.02 for every ticker.
- SPY OOS falls to 2.52-2.58; QQQ OOS is 2.61-2.62.
- Its correlation with the mix is +0.15-0.17. The wheel already sells puts into the same dips, so this is the same bet again.

## Verdict
- The edge is real on its own: positive on every ETF in every period, Sharpe about 0.5-0.6 at 15-20% exposure.
- Nothing to add to the wheel: it duplicates the dip exposure the wheel already has, as with deep_pullback.
