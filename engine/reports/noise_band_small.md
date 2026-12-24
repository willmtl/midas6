# Noise-area intraday momentum on small-cap ETFs (2026-12-24): refuted

Script: `engine/experiments/noise_band_small.py` (runs `noise_band.py` unchanged on XBI and IWC). Polygon 1m RTH bars
2020-01..2026-11. Costs: 1 bp a side (the original's), plus a 3 bp stress. IWM had already failed (Sharpe -1.23,
`noise_band.md`). Output: `noise_band_small.txt`.

| ETF | cost | Sharpe all | IS 2020-23 | OOS 2024+ | CAGR | MaxDD | Sharpe w/o top 10 days |
|---|---|---|---|---|---|---|---|
| XBI (biotech) | 1 bp | -0.23 | -0.26 | -0.21 | -4.2% | -37.9% | -0.67 |
| XBI | 3 bp | -1.05 | -1.00 | -1.20 | -14.7% | -71.0% | |
| IWC (micro caps) | 1 bp | -0.76 | -0.78 | -0.73 | -8.3% | -49.2% | -1.28 |
| IWC | 3 bp | -1.77 | -1.75 | -1.79 | -17.8% | -74.0% | |

Buy and hold: XBI Sharpe 0.40, IWC 0.44.

Tails: on XBI traded days the median is -19.7 bp and 40% win. The top 5% of days sum to +154%, the other 95% to -177%.
IWC: median -16.6 bp, top 5% +102%, the rest -153%. It is a long-option-like payoff that leaks every day it isn't
paid. Vol-targeted XBI breaks even (Sharpe +0.02).

Stack: not combined. The stream loses in both halves and at every cost, so adding it can only lower the stack
("A+3D take 4x, wait", Sharpe 2.36).

Verdict: refuted on small caps. Like IWM, the intraday trend after leaving the noise band does not persist in small caps.
