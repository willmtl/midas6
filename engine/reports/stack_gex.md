# QQQ dealer GEX as a gate on every technique (video PL7LKUsCgIQ follow-up), 2026-12-23: REFUTED

The user asked whether the order-flow video's gamma filter helps our other techniques. GEX here is a naive
estimate built from ThetaData QQQ chains: the 15:50 surface times that morning's open interest, known at the decision
(`gex_regime.gex_series`). GEX < 0 on 57-58% of QQQ sessions (SPY 61%, IWM 81%).
The bare wheel gated on GEX was already refuted (`wheel_gex.py`).

## 1. Every stream of the full mix (`stack_gex_all.py`, `stack_gex_all.txt`)
Full mix: 60.0 / 3.02 / -9.7 (CAGR / Sharpe / DD), IS 3.30, OOS 2.61. Each stream was switched off on one GEX regime:

| stream gated | off when GEX<0 | off when GEX>=0 |
|---|---|---|
| core stack | 2.78 | 2.72 |
| swing sleeve | 3.02 | 2.92 |
| shell shorts | 2.76 | 2.94 |
| gap-ups | ~2.97-3.02 | ~2.97-3.02 |

- No gate raises the mix Sharpe; the best leave it unchanged (within 0.03).
- GEX<0 days hold most of the tails. For the core stack they hold 89% of the top-1% days and 78% of the bottom-1% days, with higher means.
- So GEX marks volatile days, not bad days. Cutting either regime removes return together with risk.
- IWM wheel: a gate lifts its blend from 2.89 to 2.98, still below the mix without IWM (3.02).
- QQQ long straddles lose in both regimes.
- RSI<30 hold: untested (no saved daily series).

## 2. Per leg of the live stack (`stack_gex_legs.py`, `stack_gex_legs_1550.txt`, 15:50 quotes)
Stack "A+3D take 4x, wait", 1.25x, all-in: 48.55 / 1.95 / -19.83 (IS 2.21, OOS 1.62).

| variant | all | IS | OOS |
|---|---|---|---|
| take 4x, wait (live) | 48.55/1.95/-19.83 | 2.21 | 1.62 |
| D calendar off GEX<0 | 43.42/1.86/-19.15 | 2.14 | 1.49 |
| D calendar only GEX<0 | 44.34/1.83/-20.46 | 2.05 | 1.54 |
| D 4x GEX>0, 2x GEX<0 | 48.25/1.97/-19.40 | 2.24 | 1.61 |
| D 2x GEX>0, 4x GEX<0 | 48.80/1.93/-20.27 | 2.17 | 1.61 |
| monthly spread only GEX<0 | 49.88/1.86/-22.65 | 2.02 | 1.66 |
| monthly spread only GEX>0 | 45.04/1.72/-19.83 | 2.09 | 1.27 |
| monthly spread +1x on GEX<0 | 49.58/1.98/-21.13 | 2.16 | 1.74 |
| A only GEX<0 | 43.96/1.90/-18.56 | 2.14 | 1.58 |
| A only GEX>0 | 42.32/1.94/-19.57 | 2.16 | 1.63 |

Per-trade P&L (% of wheel equity at entry):
- **D calendar (271 trades):**
  - Means are the same in both regimes: +0.043 on GEX<0 vs +0.048 on GEX>=0.
  - GEX<0 holds 61% of the top-10% wins and 75% of the bottom-10% losses: wider, not better.
- **Monthly put spread (161 trades):**
  - Mean +0.21 on GEX<0 vs -0.13 on GEX>=0 (IS +0.16 / -0.06, OOS +0.29 / -0.22).
  - The medians are both losses: -0.69 vs -0.54.
  - The whole difference is the right tail (q95 +4.3 vs +3.0): crash payoffs land in GEX<0 regimes.
  - Quintiles are not monotonic. Q1 (most negative) -0.10, Q2 +0.29, Q3 -0.09, Q4 -0.12, Q5 -0.05.
- **A held spread (112 trades):**
  - GEX<0 mean +0.31 vs +0.21, with q05 -0.23 vs -0.12.
  - GEX<0 holds 75% of the top-10% and 67% of the bottom-10% trades: wider again.

## Verdict
No gate on any leg or stream improves the stack.
- The one row above the live stack, "monthly spread +1x on GEX<0" (Sh 1.98 vs 1.95, OOS 1.74 vs 1.62), adds leverage exactly where crashes cluster.
  - DD worsens: -21.1 vs -19.8.
  - Its gain rests on a handful of right-tail spread payoffs (53 GEX<0 trades) whose quintile pattern is not monotonic.
- Not adopted. GEX stays a volatility label, not a filter.

Runner fix made along the way: `_run_1550.py` now maps `os.replace` and append-mode report writes to `_1550` names too.
