# ttt_40_contract_sizing

Item 40, contract sizing sensitivity. Whole-contract QQQ wheel replay on the 16:15 EOD chains (2020-2026): the ~0.20-delta
put in the expiry closest to 7 DTE (3-12, at the bid, spread <= 10% of mid + 0.05, as ttt_22), held to expiry; assigned when the
expiry close < K (100 shares a contract at K); while shares are held, the 0.50-delta ~7-DTE call on every lot (shares // 100)
the session after each call expiry; called away when the close > K. Fee $0.65 a contract a fill. Cash earns 0.
Identical paths with one input moved, for starting cash at each contract threshold n x 100 x K0 (n = 1..10, K0 = first put
strike): base = threshold + $100, start-below = threshold - $100; fee 0 / 1.30; deposit +$1,000 at session 250; assignment cash
-$1,000 at the first assignment (slippage). Sizing rules: floor (whole contracts the cash can secure), reserve (floor on cash
minus a fixed 5% of the starting cash), nearest (round to the nearest contract; a violation = collateral above cash).
Per (rule, perturbation): orders with a different contract count (IS 2020-23 / OOS 2024+), idle cash (% of equity, put days),
sessions from the first changed order until 10 orders in a row agree again (nan = never), max drawdown and final equity
difference vs base (tails over n).
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_40_contract_sizing.py
shortcut: calls on every session (not the live call_signal), no early assignment, odd-lot shares are just held.

K0 = 212 (first put strike); thresholds $21,250 .. $212,500.
Per rule over all perturbations: floor: changed orders median 3, never reconverge 8.0 of 50, |final equity diff| median 0.48%, |MaxDD diff| max 4.13 pts; nearest: changed orders median 4, never reconverge 7.0 of 50, |final equity diff| median 0.59%, |MaxDD diff| max 2.30 pts; reserve: changed orders median 4, never reconverge 8.0 of 50, |final equity diff| median 0.60%, |MaxDD diff| max 4.62 pts

## Perturbation vs base (tails over n = 1..10)

| rule | perturbation | changed orders median (q10 / q90) of ~orders | IS / OOS median | never reconverge (of 10) | reconverge sessions median | MaxDD diff q10 / q50 / q90 (pts) | final equity diff q10 / q50 / q90 % |
|---|---|---|---|---|---|---|---|
| floor | start -$200 (below threshold) | 4 (1 / 5) of 288 | 2 / 0 | 0 | 68 | -0.06 / -0.03 / 0.01 | -0.78 / -0.37 / -0.13 |
| floor | fee 0 | 2 (0 / 5) of 288 | 0 / 1 | 3 | 69 | 0.01 / 0.01 / 0.01 | 0.29 / 0.48 / 0.85 |
| floor | fee 1.30 | 3 (0 / 7) of 288 | 0 / 2 | 4 | 72 | -0.01 / -0.01 / -0.01 | -1.15 / -0.39 / 0.05 |
| floor | deposit +$1k @250 | 4 (1 / 8) of 288 | 1 / 2 | 1 | 49 | 0.00 / 0.00 / 0.00 | 0.34 / 1.09 / 3.43 |
| floor | assignment cash -$1k | 6 (3 / 12) of 288 | 4 / 4 | 0 | 66 | -2.50 / -0.85 / -0.51 | -2.67 / -1.07 / 0.36 |
| reserve | start -$200 (below threshold) | 2 (0 / 5) of 288 | 0 / 0 | 4 | 58 | -0.04 / -0.02 / -0.02 | -0.56 / -0.17 / -0.01 |
| reserve | fee 0 | 2 (1 / 9) of 288 | 0 / 2 | 1 | 61 | -0.33 / 0.01 / 0.01 | 0.32 / 0.61 / 1.13 |
| reserve | fee 1.30 | 3 (0 / 6) of 288 | 2 / 1 | 2 | 66 | -0.02 / -0.01 / -0.01 | -0.90 / -0.60 / 0.03 |
| reserve | deposit +$1k @250 | 6 (2 / 9) of 288 | 2 / 2 | 1 | 75 | 0.00 / 0.00 / 0.02 | 0.21 / 1.30 / 2.49 |
| reserve | assignment cash -$1k | 6 (4 / 12) of 288 | 4 / 3 | 0 | 55 | -2.20 / -0.85 / -0.51 | -2.25 / -0.75 / -0.29 |
| nearest | start -$200 (below threshold) | 2 (0 / 3) of 288 | 1 / 0 | 2 | 55 | -0.09 / -0.03 / -0.02 | -0.54 / -0.22 / -0.13 |
| nearest | fee 0 | 3 (0 / 9) of 288 | 2 / 1 | 2 | 59 | 0.01 / 0.02 / 0.03 | 0.25 / 0.58 / 1.02 |
| nearest | fee 1.30 | 4 (1 / 7) of 288 | 2 / 1 | 1 | 71 | -0.03 / -0.02 / -0.01 | -0.83 / -0.59 / -0.14 |
| nearest | deposit +$1k @250 | 6 (1 / 20) of 288 | 4 / 2 | 1 | 96 | 0.00 / 0.00 / 0.05 | 0.40 / 1.14 / 2.04 |
| nearest | assignment cash -$1k | 8 (1 / 20) of 288 | 6 / 2 | 1 | 68 | -1.61 / -0.71 / -0.51 | -2.82 / -0.83 / -0.45 |

## Base paths

| rule | n (contracts at start) | CAGR | Sharpe | Omega | MaxDD | idle cash % (put days) | collateral violations |
|---|---|---|---|---|---|---|---|
| floor | 1 | 0.12 | 0.05 | 1.07 | -11.07 | 99.3 | 0 |
| floor | 2 | 3.35 | 0.39 | 1.14 | -14.36 | 71.4 | 0 |
| floor | 3 | 4.72 | 0.47 | 1.15 | -15.54 | 23.9 | 0 |
| floor | 4 | 5.15 | 0.51 | 1.16 | -16.13 | 21.6 | 0 |
| floor | 5 | 5.37 | 0.50 | 1.15 | -16.48 | 14.6 | 0 |
| floor | 6 | 5.70 | 0.53 | 1.16 | -16.72 | 12.4 | 0 |
| floor | 7 | 6.20 | 0.56 | 1.17 | -16.89 | 10.6 | 0 |
| floor | 8 | 6.06 | 0.54 | 1.16 | -17.01 | 9.0 | 0 |
| floor | 9 | 6.18 | 0.55 | 1.17 | -17.11 | 7.9 | 0 |
| floor | 10 | 6.11 | 0.54 | 1.16 | -17.19 | 7.2 | 0 |
| reserve | 1 | -0.11 | 0.02 | 1.03 | -10.70 | 99.7 | 0 |
| reserve | 2 | 3.57 | 0.51 | 1.16 | -9.41 | 72.8 | 0 |
| reserve | 3 | 5.05 | 0.56 | 1.17 | -11.99 | 27.8 | 0 |
| reserve | 4 | 4.76 | 0.53 | 1.16 | -13.47 | 26.0 | 0 |
| reserve | 5 | 5.78 | 0.58 | 1.17 | -14.36 | 18.1 | 0 |
| reserve | 6 | 5.61 | 0.56 | 1.17 | -14.95 | 17.0 | 0 |
| reserve | 7 | 5.97 | 0.58 | 1.17 | -15.37 | 15.0 | 0 |
| reserve | 8 | 5.39 | 0.52 | 1.15 | -15.69 | 14.2 | 0 |
| reserve | 9 | 5.80 | 0.56 | 1.16 | -15.93 | 12.9 | 0 |
| reserve | 10 | 5.83 | 0.54 | 1.16 | -15.41 | 11.7 | 0 |
| nearest | 1 | 8.79 | 0.55 | 1.16 | -22.87 | -38.1 | 282 |
| nearest | 2 | 7.14 | 0.59 | 1.18 | -17.85 | 2.9 | 135 |
| nearest | 3 | 6.98 | 0.60 | 1.18 | -17.87 | -1.6 | 151 |
| nearest | 4 | 6.25 | 0.51 | 1.15 | -17.87 | -0.4 | 153 |
| nearest | 5 | 6.96 | 0.58 | 1.17 | -17.88 | -1.0 | 170 |
| nearest | 6 | 6.33 | 0.52 | 1.16 | -17.88 | 0.8 | 129 |
| nearest | 7 | 6.61 | 0.56 | 1.17 | -17.88 | 0.1 | 138 |
| nearest | 8 | 6.65 | 0.55 | 1.16 | -17.88 | -0.2 | 154 |
| nearest | 9 | 6.71 | 0.56 | 1.17 | -17.09 | 0.3 | 139 |
| nearest | 10 | 6.72 | 0.56 | 1.17 | -17.17 | -0.1 | 147 |

