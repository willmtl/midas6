# MOVE jumps while TLT options lag (list 8 #10): refuted before pricing options

Script `engine/experiments/move_tlt_iv_lag.py`, output `move_tlt_iv_lag.txt`. Data:
- TLT 30d implied vol: Cboe VXTLT.
- Rate vol: ICE MOVE (Yahoo ^MOVE).
- 10y yield: ^TNX.
- TLT adjusted closes.
- Period: 2010-2026.

Fit, past 250 sessions only: log VXTLT ~ log MOVE + log 10y yield. The average elasticity to MOVE is +0.84.

Signal: MOVE up >= 10% on the day while the VXTLT residual falls to z <= -1.5, i.e. TLT options barely reprice.

| group | n | residual catch-up h5 (log pts, median) | fwd 21d RV - VXTLT (vol pts, median) | win | IS / OOS median |
|---|---|---|---|---|---|
| MOVE +10%, VXTLT lags | 3 | +5.5 | -8.9 | 33% | -5.6 / -8.9 |
| MOVE +10%, VXTLT kept up | 54 | -5.0 | -2.8 | 19% | -2.0 / -4.7 |
| VXTLT lags with no MOVE jump | 58 | +6.0 | -1.7 | 31% | -1.2 / -3.6 |
| all days | 3,658 | -0.1 | -1.7 | 26% | -1.5 / -2.8 |

- **Only 3 events in 17 years:** 2014-10-15, 2023-07-06 and 2026-03-26.
- **The catch-up isn't caused by MOVE.** The residual does close (+5.5 log points in 5 sessions), but by the same amount when VXTLT lags with no MOVE jump (+6.0). That is ordinary mean reversion of a fitted residual (fit noise, or quote-time differences between MOVE and VXTLT closes), not a lag behind rate vol.
- **Buying TLT vol loses money.** Forward realized vol sits below the implied vol at entry, by 8.9 vol points (median) after the signal and 1.7 on all days. A delta-hedged long straddle would lose before costs; only one of the 3 events comes out about even (+0.2).
- **No option leg priced.** Buying vol fails before costs. Not tested: a looser trigger (MOVE +5% or z <= -1). On all 70 MOVE +10% days, forward RV - VXTLT has a median of -2.3 vol points, win 21%, IS -1.8 / OOS -4.0.
