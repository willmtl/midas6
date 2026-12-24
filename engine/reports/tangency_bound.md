# Hindsight Sharpe bound: stack + 17 cached streams (`swing_wheel/tangency_bound.py`)
Tangency portfolio (max Sharpe; any weights, shorts and leverage allowed) fitted on the window it is scored on. Excess over
bills, 2020-03-03 .. 2026-12-18, n 1710. No real blend of these streams can beat these numbers.

| window | stack alone | hindsight tangency | top weights |
|---|---|---|---|
| all | 2.19 | 3.10 | rsi2 0.29, stack 0.13, etf resid L10 0.10, cef L/S quintile 0.09 |
| IS 2020-23 | 2.42 | 3.89 | rsi2 0.17, stack 0.11, etf trend 126 0.11, atm short small 5 0.09 |
| OOS 2024+ | 1.91 | 3.40 | rsi2 0.25, etf resid L10 0.10, cef L/S z<-1 0.09, fx carry 0.09 |

IS-fit weights scored OOS: 1.46.

Sharpe 4 is out of reach with every stream tested so far, even with perfect hindsight, shorting and leverage. Reaching it
needs a new stream that is not in this set and has Sharpe >= ~3 on its own.
