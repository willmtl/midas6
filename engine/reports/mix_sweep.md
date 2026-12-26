# Idle capital to the stack, no leverage (2026-12-25)

User: "keep improving our cagr and sharpe without leverage/margin for now". The script is
`engine/experiments/swing_wheel/mix_sweep.py`; output is in `mix_sweep.txt`.

## Idea
In `mix_unlevered.md`, every technique had a fixed slice of capital that sat in bills on its idle days:
- the shares leg is active 39% of days;
- the buyback day trade 22%;
- the BTC sleeve 28%;
- capitulation buying 36%.

Here each technique takes its weight × that day's activity, and the stack holds the rest:
- shares leg: open trades / 20;
- buyback day trade: trade days;
- BTC legs: their position, known the day before.

Positions never exceed equity: the overlays' total use stays at or below 1 on IS (full-period max printed).
- Noise band, RSI(2), CEF and bull call keep their slice every day.
- Changing the stack's size costs 2 bp (5 bp in the check).
- Weights are picked on IS 2020-23; OOS 2024+ is read once.

## Results (full CAGR / Sharpe / DD)
[… 26 lines elided …]
Unlevered sweep (`mix_sweep.py`): overlays take weight x activity (shares open/20, buyback days, BTC position), stack holds the
rest, never above equity. IS Sharpe >= 3.1 pick: 67.3 / 2.97 / -12.5, OOS 55.3 / 2.80, ex-2020 57.4 / 2.81, ex best 10 days 55.0,
beats stack alone 6/7 years; matches the levered live mix (58.1 / 2.98) with no margin. Overlays: shares 72% (3.6%/trade, cap 20),
buyback 22, BTC sleeve 18 gated + 20, capitulation 44, bull call 4. Caveat: stack scaled daily (options inside); BTC rules full-history fit.
