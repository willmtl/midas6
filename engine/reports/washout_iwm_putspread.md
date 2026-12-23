# Washout cluster book hedged with an IWM put spread instead of an IWM short

Script: `engine/experiments/hedge_tests/washout_iwm_putspread.py` (common code `hedge_tests/common.py`). Raw output: `washout_iwm_putspread.txt`.

## Question
The washout cluster book (`engine/reports/cluster_sleeve.csv`, `x_unhedged_K20`) was hedged with an IWM short; next to the bare
wheel that took OOS Sharpe 1.42 to 1.54. Does a cash-funded IWM put spread keep that benefit next to the full stack
(guarded QQQ stack + pullback sleeve, `no_short_combo.py` gb: 42.15% CAGR / Sharpe 2.49 / DD -10.98) after paying the premium?

## Setup
- Book exposure f = `f_all_K20_c50` (on 32% of sessions, mean 0.24 when on). The original hedge leg (x_hedged - x_unhedged)
  is ~ -f x IWM return (corr 0.84), so it is an IWM short sized by f.
- Put spread: one at a time while f > 0, first expiration >= 30 DTE, rolled < 7 DTE, resized when off target by > 50%.
  Bought at ask/bid, marked at mid, IWM 15:50 chain (`chain_1550`). Strikes 1.00/0.90, 0.97/0.87, 1.00/0.95 of spot;
  size = notional x1 (shares = f x equity / spot), or net delta matched to the short x1 / x0.5.
- Split IS 2020-23 / OOS 2024+; tails: book's 10 worst weeks; hedge P&L without its 5 best weeks.

## Results (stack + book + hedge)
| variant | CAGR / Sharpe / DD | IS | OOS |
|---|---|---|---|
| stack alone | 42.15 / 2.49 / -10.98 | 2.60 | 2.37 |
| + book unhedged | 48.40 / 2.41 / -12.11 | 2.38 | 2.46 |
| + book, IWM short | 46.87 / **2.53** / -10.98 | 2.57 | 2.47 |
| + book, put 1.00/0.90 notional x1 | 47.04 / 2.46 / -10.98 | 2.46 | 2.47 |
| + book, put 1.00/0.90 delta x0.5 | 46.02 / 2.47 / -10.98 | 2.49 | 2.45 |
| + book, put 1.00/0.90 delta x1 | 43.49 / 2.41 / -10.98 | 2.46 | 2.33 |
| best others (0.97/0.87, 1.00/0.95) | 42.6-47.5 / 2.35-2.47 | 2.37-2.51 | 2.25-2.47 |

Book alone (excess Sharpe): unhedged 0.80 (IS 0.74 / OOS 1.00); IWM short 0.79; best put spread 0.75 (1.00/0.95 notional);
delta-matched x1 spreads 0.07-0.16 (premium 60-72 pt over 32 trades).

Tails: every hedge loses in total (IWM short -8.4 pt, put spreads -4.8 to -28.6 pt). Without each hedge's 5 best weeks
(mostly 2020-03 and 2022-01) the loss doubles (put 1.00/0.90 notional: -7.1 to -14.1; IWM short -8.4 to -16.3). In the
book's 10 worst weeks the notional put spreads pay 0-2.6 pt, mostly in March 2020; in 2023-11, 2026-03 and 2022-11 they
pay ~0, while the short paid 0.3-1.1. Max DD stays -10.98 in all hedged rows (the stack's own drawdown sets it).

## Verdict: refuted
The put spread does not keep the short's benefit next to the stack. Best put row Sharpe 2.47 (IS 2.46-2.49) vs the IWM
short's 2.53 (IS 2.57) and the stack alone 2.49; OOS is a tie at 2.45-2.47. Premium costs more than the put saves outside
the March 2020 crash. If the book is added, hedge with the IWM short (or not at all); a put spread is only worse.
