# List 12 #55: silver underreacting to gold and industrial metals moving together

Script: `engine/experiments/slv_underreact.py`; output `slv_underreact.txt`.

## Test
- Rolling 250-session OLS of SLV's 5-session return on the 5-session returns of GLD and DBB (base metals), past only.
- Signal day: GLD and DBB move in the same direction, each by more than 0.5 sd, and SLV falls short of the fitted move by more than 1 residual sd. Trade SLV in the direction of the metals move, thinned to one signal per 5 sessions.
- Holds of 5 and 10 sessions. Controls: every same-direction metals day (no underreaction filter), and SLV's own 5-session momentum.
- 2007-01..2026-12: 225 underreaction days, 120 trades.

## Result (mean / median bp per trade)
| rule | pre-2020 | IS 2020-23 | OOS 2024+ |
|---|---|---|---|
| underreaction, 5 sessions | +136.8 / +64 | +32.1 / **-18.2** (n31) | +16.7 / +96.5 (n19) |
| underreaction, 10 sessions | | -111 / -154 | +50 / +65 |

- The 5-session rule without its top 5% of trades: +65.6 bp mean.
- The controls (all same-direction days; SLV momentum) do as well or better on the 10-session OOS hold, so the underreaction filter adds nothing.

## Verdict
**Refuted.** The IS median is negative, n is tiny (31 IS, 19 OOS), and the plain controls match the OOS result. SLV spreads were not priced.
