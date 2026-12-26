# Calls as leverage on every technique (2026-12-26)

Script `engine/experiments/swing_wheel/call_leverage.py`, outputs `call_leverage_0..8.txt` (variants: delta 0.50 / 0.70 / 0.85 x
30-60 / 90-150 / 250-500 DTE). Same exposure as the shares (equal delta), premium is the capital, freed capital goes to the stack.
Shares leg (cap-20 swing trades) and the 3 BTC legs (IBIT calls, Nov 2024+). Ask in / bid out, marks at mid.
Baselines: main mix 67.3 / 2.97 (OOS 2.80); with BTC legs as IBIT shares from Nov 2024: 69.1 / 3.03 (OOS 2.95).

| variant | trades priced, median premium | shares leg ex top 5, IS shares vs calls | OOS shares vs calls | BTC sleeve 2024+ calls (shares +13.0%) | mix, same weights (OOS Sharpe) | refit CAGR / Sharpe |
|---|---|---|---|---|---|---|
| 0.50, 30-60 | 103, 12% | +507% vs +170% | +14.9% vs -9.6% | +0.0% | 69.2 / 2.65 (2.73) | 57.5% / 2.94 |
| 0.50, 90-150 | 115, 16% | +502% vs +230% | +85.1% vs -2.0% | -5.3% | 68.5 / 2.61 (2.65) | 56.9% / 2.91 |
| 0.50, 250-500 | 116, 23% | +509% vs +217% | +73.5% vs -13.0% | -10.9% | 67.0 / 2.61 (2.61) | 56.6% / 2.90 |
| 0.70, 30-60 | 104, 16% | +495% vs +259% | +14.9% vs -9.9% | -0.3% | 69.3 / 2.65 (2.72) | 57.5% / 2.94 |
| 0.70, 90-150 | 116, 22% | +499% vs +278% | +85.1% vs +7.3% | -2.1% | 69.0 / 2.62 (2.68) | 57.3% / 2.92 |
| 0.70, 250-500 | 116, 30% | +502% vs +284% | +85.1% vs +2.8% | -7.4% | 67.5 / 2.62 (2.63) | 56.9% / 2.91 |
| 0.85, 30-60 | 104, 22% | +507% vs +296% | +14.9% vs -11.9% | +1.8% | 69.4 / 2.68 (2.74) | 57.9% / 2.94 |
| 0.85, 90-150 | 116, 29% | +499% vs +296% | +85.1% vs -0.4% | -0.0% | 68.7 / 2.62 (2.68) | 57.1% / 2.93 |
| 0.85, 250-500 | 116, 39% | +509% vs +312% | +73.5% vs -1.8% | -5.9% | 67.3 / 2.62 (2.63) | 56.5% / 2.91 |

Refit = weights refit on IS with IS Sharpe >= 3.1; it cuts the shares leg to keep Sharpe, and CAGR falls to 56-58% at Sharpe 2.90-2.94.

Verdict: refuted in all 9 variants. Calls keep about the same CAGR with the freed capital in the stack, but Sharpe drops from
3.03 to 2.61-2.68 and the tails get worse in both periods. Deeper and longer calls lose less (the 0.85-delta LEAPS keep 60% of the
IS tail), but never match shares. On the BTC legs, IBIT calls make -11% to +2% vs +13% on shares. Why: we buy dips when IV is high
(crush), hold short (spread paid each trade), and the stack already puts idle capital to work, so freeing capital adds little.
