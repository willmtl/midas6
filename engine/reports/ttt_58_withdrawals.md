# ttt_58_withdrawals

Item 58, do scheduled withdrawals force position reductions during recoveries? Live stack (A+3D take 4x, wait; 1x
all-in, 2020-03+) daily returns and the wheel's share-held mask from ttt_stack_legs.py. Accounts of $100k / $250k / $1M;
withdrawals of 4% and 8% a year of the starting value, paid monthly, quarterly or yearly (first session of the period).
Net equity E_t = E_{t-1} (1 + r_t) - W_t. Recovery = from the trough of a gross-stack drawdown deeper than 4% until the
gross stack regains its peak (ttt_25 episodes). A withdrawal forces a reduction when:
  put day: whole 0.20-delta puts (K ~ 0.97 S, 100 K collateral each) floor(E / 100K) drop by >= 1 contract;
  share-held day: the wheel's cash is spent on the shares (need ~1x equity), so it is paid by selling shares (any W > 0 on a
  held day; whole 100-share lots: ceil(W / 100 S) lots, the rest of the lot's covered call bought back).
Compared: rate of forced reductions per withdrawal in recoveries vs outside; the contract count at each recovery end vs the
no-withdrawal account (same start); sessions to regain the net account's own prior peak vs the gross stack's.
Policy: a cash reserve of one year of withdrawals held outside the stack (T-bill 0) refilled only at a new net high: forced
reductions and CAGR drag. IS 2020-23 / OOS 2024+.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_58_withdrawals.py
shortcut: contracts from equity / strike, not a whole-contract replay (40 does that); the 1x stack (the 1.25x account
  borrows on held days anyway); a lot sold for a withdrawal is not re-bought until the next put cycle (not modelled).

recovery windows: 12, 27.8% of sessions; share-held on 32.8% of recovery sessions vs 54.0% outside; gross stack regains its peak in median 12 sessions (max 150)

| account | rate | paid | withdrawals | forced in recovery % | forced outside % | of which share sales (rec / out) | lots sold max | contracts at recovery ends vs none (median) | regain sessions median / max (gross) | never regained | CAGR | Sharpe | Omega | MaxDD | IS / OOS Sharpe |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| $100k | 4% | M | 81 | 27 | 53 | 6 / 31 | 1 | -1 | 16 / 190 (12 / 150) | 0 | 43.36 | 2.23 | 1.59 | -11.30 | 2.29 / 2.14 |
| $100k | 4% | M +1y reserve | 81 | 0 | 0 | 0 / 0 | 0 | -1 | 16 / 190 (12 / 150) | 0 | 42.55 | 2.22 | 1.59 | -11.20 | 2.29 / 2.14 |
| $100k | 4% | Q | 27 | 33 | 67 | 2 / 13 | 1 | -1 | 16 / 190 (12 / 150) | 0 | 43.29 | 2.22 | 1.59 | -11.45 | 2.29 / 2.14 |
| $100k | 4% | Y | 6 | 50 | 50 | 1 / 2 | 1 | -1 | 18 / 192 (12 / 150) | 0 | 43.60 | 2.23 | 1.59 | -12.11 | 2.31 / 2.13 |
| $100k | 8% | M | 81 | 27 | 53 | 6 / 31 | 1 | -2 | 18 / 195 (12 / 150) | 0 | 41.28 | 2.14 | 1.56 | -11.39 | 2.17 / 2.09 |
| $100k | 8% | M +1y reserve | 81 | 0 | 0 | 0 / 0 | 0 | -2 | 18 / 195 (12 / 150) | 0 | 39.51 | 2.12 | 1.56 | -11.16 | 2.16 / 2.09 |
| $100k | 8% | Q | 27 | 33 | 67 | 2 / 13 | 1 | -2 | 18 / 195 (12 / 150) | 0 | 41.13 | 2.12 | 1.56 | -11.71 | 2.15 / 2.08 |
| $100k | 8% | Y | 6 | 100 | 100 | 1 / 2 | 1 | -2 | 24 / 198 (12 / 150) | 0 | 41.79 | 2.13 | 1.56 | -13.09 | 2.19 / 2.05 |
| $250k | 4% | M | 81 | 27 | 54 | 6 / 31 | 1 | -2 | 16 / 190 (12 / 150) | 0 | 43.36 | 2.23 | 1.59 | -11.30 | 2.29 / 2.14 |
| $250k | 4% | M +1y reserve | 81 | 0 | 0 | 0 / 0 | 0 | -2 | 16 / 190 (12 / 150) | 0 | 42.55 | 2.22 | 1.59 | -11.20 | 2.29 / 2.14 |
| $250k | 4% | Q | 27 | 33 | 71 | 2 / 13 | 1 | -2 | 16 / 190 (12 / 150) | 0 | 43.29 | 2.22 | 1.59 | -11.45 | 2.29 / 2.14 |
| $250k | 4% | Y | 6 | 50 | 50 | 1 / 2 | 1 | -2 | 18 / 192 (12 / 150) | 0 | 43.60 | 2.23 | 1.59 | -12.11 | 2.31 / 2.13 |
| $250k | 8% | M | 81 | 32 | 53 | 6 / 31 | 1 | -4 | 18 / 195 (12 / 150) | 0 | 41.28 | 2.14 | 1.56 | -11.39 | 2.17 / 2.09 |
| $250k | 8% | M +1y reserve | 81 | 0 | 0 | 0 / 0 | 0 | -5 | 18 / 195 (12 / 150) | 0 | 39.51 | 2.12 | 1.56 | -11.16 | 2.16 / 2.09 |
| $250k | 8% | Q | 27 | 33 | 76 | 2 / 13 | 1 | -4 | 18 / 195 (12 / 150) | 0 | 41.13 | 2.12 | 1.56 | -11.71 | 2.15 / 2.08 |
| $250k | 8% | Y | 6 | 100 | 75 | 1 / 2 | 1 | -4 | 24 / 198 (12 / 150) | 0 | 41.79 | 2.13 | 1.56 | -13.09 | 2.19 / 2.05 |
| $1000k | 4% | M | 81 | 32 | 58 | 6 / 31 | 1 | -7 | 16 / 190 (12 / 150) | 0 | 43.36 | 2.23 | 1.59 | -11.30 | 2.29 / 2.14 |
| $1000k | 4% | M +1y reserve | 81 | 0 | 0 | 0 / 0 | 0 | -10 | 16 / 190 (12 / 150) | 0 | 42.55 | 2.22 | 1.59 | -11.20 | 2.29 / 2.14 |
| $1000k | 4% | Q | 27 | 50 | 86 | 2 / 13 | 1 | -8 | 16 / 190 (12 / 150) | 0 | 43.29 | 2.22 | 1.59 | -11.45 | 2.29 / 2.14 |
| $1000k | 4% | Y | 6 | 100 | 100 | 1 / 2 | 1 | -6 | 18 / 192 (12 / 150) | 0 | 43.60 | 2.23 | 1.59 | -12.11 | 2.31 / 2.13 |
| $1000k | 8% | M | 81 | 41 | 64 | 6 / 31 | 1 | -15 | 18 / 195 (12 / 150) | 0 | 41.28 | 2.14 | 1.56 | -11.39 | 2.17 / 2.09 |
| $1000k | 8% | M +1y reserve | 81 | 0 | 0 | 0 / 0 | 0 | -21 | 18 / 195 (12 / 150) | 0 | 39.51 | 2.12 | 1.56 | -11.16 | 2.16 / 2.09 |
| $1000k | 8% | Q | 27 | 67 | 90 | 2 / 13 | 2 | -15 | 18 / 195 (12 / 150) | 0 | 41.13 | 2.12 | 1.56 | -11.71 | 2.15 / 2.08 |
| $1000k | 8% | Y | 6 | 100 | 100 | 1 / 2 | 4 | -13 | 24 / 198 (12 / 150) | 0 | 41.79 | 2.13 | 1.56 | -13.09 | 2.19 / 2.05 |

