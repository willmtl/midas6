# RSI(2) dip-buy as carve-out from the stack (2026-12-23)

Script: `engine/experiments/swing_wheel/rsi2_carveout.py`. Base = guarded stack + pullback sleeve (no_short_combo.py). When an ETF of the 15 fires, slot k moves from the base into it (no leverage, cap 100%); idle otherwise.
CAGR / Sharpe / MaxDD: full | IS 2020-23 | OOS 2024+; excess = Sharpe over DTB3.

| version | full | IS | OOS | excess Sharpe (IS, OOS) |
|---|---|---|---|---|
| base 100% | 42.21 / 2.49 / -10.98 | 42.28 / 2.60 / -6.99 | 42.11 / 2.37 / -9.35 | 2.29 (2.47, 2.09) |
| blend base 50% + RSI2 1/15 50% (old best) | 23.33 / 2.73 / -5.83 | 22.34 / 2.78 / -5.16 | 24.62 / 2.69 / -4.53 | 2.36 (2.52, 2.18) |
| carve-out slot 1/15 (avg 12%) | 41.80 / 2.59 / -9.97 | 42.86 / 2.70 / -5.85 | 40.44 / 2.46 / -8.78 | 2.38 (2.56, 2.16) |
| carve-out slot 0.10 (avg 17%) | 41.01 / 2.54 / -9.70 | 42.73 / 2.66 / -5.84 | 38.82 / 2.39 / -9.70 | 2.33 (2.52, 2.09) |
| carve-out slot 0.50 (avg 42%) | 33.66 / 1.94 / -13.97 | 37.32 / 2.07 / -13.97 | 29.06 / 1.76 / -11.38 | 1.75 (1.95, 1.48) |

(slots 0.20 / 0.33 lower again: 0.33 excess 1.94.)

Verdict: carve-out at 1/15 matches the old best excess Sharpe (2.38 vs 2.36) at 41.80 CAGR instead of 23.33; vs base +0.09 excess Sharpe, -0.41 CAGR, MaxDD -9.97 vs -10.98. Bigger slots hurt (concentration in dips that keep falling). Sharpe 4 not reached. Trade costs as in run() (COST per turnover).

## On the live stack alone (no sleeve, no vol guard), 2026-12-23

| version | full | IS | OOS | excess Sharpe (IS, OOS) |
|---|---|---|---|---|
| live stack | 44.90 / 2.36 / -10.98 | 46.77 / 2.53 / -7.27 | 42.52 / 2.17 / -9.19 | 2.18 (2.41, 1.91) |
| carve-out slot 1/15 (avg 12%) | 43.96 / 2.42 / -9.97 | 47.07 / 2.60 / -6.62 | 40.02 / 2.20 / -8.70 | 2.23 (2.47, 1.93) |
| carve-out slot 0.10 (avg 17%) | 42.96 / 2.37 / -10.90 | 46.81 / 2.56 / -6.93 | 38.11 / 2.13 / -10.90 | 2.19 (2.44, 1.86) |

On the live stack the gain is small: +0.06 Sharpe full, +0.03 OOS, for -0.94 CAGR full and -2.50 OOS. Not worth 15 extra ETF positions in live.
