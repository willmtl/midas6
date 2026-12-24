# Flagship gate on SPY / IWM instead of QQQ

Script: `engine/experiments/swing_wheel/stack_flag_gate_spy.py`. Same setup as stack_flag_gate (rotation weights fixed, gate turns flagship 0.1 to cash, yesterday's close). SPY/IWM via yfinance.

| Gate on flagship | All CAGR/Sh/DD | IS | OOS | w/o best 10 | flagship on | mix Jul-Nov 2026 |
|---|---|---|---|---|---|---|
| none (current rotation) | 58.3/3.20/-9.7 | 3.52 | 2.74 | 2.96 | 100% | +11.4% |
| SPY > 200d | 57.4/3.18/-9.7 | 3.50 | 2.74 | 2.95 | 80% | +11.4% |
| SPY > 100d | 57.5/3.19/-9.7 | 3.51 | 2.75 | 2.96 | 76% | +11.4% |
| SPY > 50d | 57.2/3.18/-9.8 | 3.52 | 2.71 | 2.94 | 72% | +11.1% |
| SPY 50d > 200d | 55.8/3.13/-9.7 | 3.44 | 2.70 | 2.89 | 81% | +11.4% |
| IWM > 200d | 55.9/3.15/-9.8 | 3.48 | 2.70 | 2.92 | 66% | +11.6% |
| IWM > 100d | 56.9/3.19/-9.4 | 3.52 | 2.73 | 2.96 | 61% | +12.0% |
| IWM > 50d | 55.9/3.13/-10.2 | 3.51 | 2.61 | 2.89 | 60% | +11.0% |
| IWM 50d > 200d | 54.3/3.08/-9.7 | 3.36 | 2.68 | 2.83 | 67% | +11.4% |

Findings:
- SPY 200d/100d gates are neutral (Sharpe -0.01..-0.02, OOS same), CAGR -1. Using SPY for the flagship gate is fine but buys nothing measurable.
- SPY gates did not trigger in Jul-Nov 2026 (mix return unchanged): SPY stayed above its 100d/200d, so no SPY gate would have avoided the recent flagship loss.
- IWM > 100d is the only gate that touched the recent run (+12.0% vs +11.4%, DD -9.4) at equal Sharpe; others lose.
