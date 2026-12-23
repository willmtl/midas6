# Sell the rip: RSI(2) short in a bear regime (video APyaYpeG6tg, Quantified Strategies)

The video has no captions, and quantifiedstrategies.com blocks automated fetches. I fixed the standard rules before running, so these are not the video's exact rules.

## Rules
- Entry: short at the next open when RSI(2) > 90 (or > 95). Bear filter: close < SMA200; the "always" variant drops it.
- Exit: cover on the first close below the prior day's low, or the RSI(2) < 50 variant.
- Costs and data:
  - 1 bp a side; borrow cost ignored;
  - daily adjusted bars 2000-2026; IS 2020-23, OOS 2024+.

Script: `engine/experiments/sell_rip.py`. Raw output: `engine/reports/sell_rip.txt`.

## Results (Sharpe, bear RSI2>90 with the exit below the prior low)
| | all | 2000-19 | IS 20-23 | OOS 24+ | exposure |
|---|---|---|---|---|---|
| SPY | +0.35 | +0.40 | +0.81 | -1.20 | 6% |
| QQQ | +0.02 | -0.01 | +0.70 | -0.85 | 6% |
| IWM | +0.49 | +0.54 | +0.47 | +0.14 | 7% |

- Without the bear filter: SPY +0.08, QQQ -0.20, IWM +0.10, with drawdowns of 29-66%. Shorting rips in a bull market is a loser.
- IWM with the RSI<50 exit is the best cell: all +0.50, IS +0.72, OOS +0.58. But CAGR is only +2.6% at about 6% exposure, and the OOS has few trades (4% exposure, about 2 years).
- Tails: SPY/IWM top 5% of days carry 110-140% of P&L. The P&L is spread across trades, not one lucky crash, but every bucket is small.

## Verdict
REFUTED for SPY/QQQ: it works IS (the 2022 bear) and loses OOS. IWM is a weak positive with almost no exposure. The CAGR is too small to matter as a mix leg, so it was not tested in the mix. The wheel's existing hedges and regime switches already cover bear-market exposure.
