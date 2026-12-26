# Best unlevered mix of every technique, long-only and with shorting (2026-12-25)

Goal (user): "mix and match our technique to create the best possible sharpe and cagr, no leverage, no shorting. But also show
us what the shorting version looks like". Script `engine/experiments/swing_wheel/mix_unlevered.py`, output `mix_unlevered.txt`.

## Method
- Every technique is a sleeve per $1 of its own capital and never holds more than that $1. Returns are excess over bills, daily.
  - Stack: guarded stack plus the pullback10 swing sleeve (the swing sleeve takes its 30% from the stack).
  - Shares leg: at most 20 open trades at 5% each.
  - BTC sleeve: divided by 1.5, so the near-cost ×1.5 fits in its capital. Realistic version: +1 day lag, 30 bp per change.
  - Shell shorts: per $1 of peak gross (1.66).
  - Intraday legs (buyback day trade, noise band) use capital all day: no intraday leverage.
- Weights are ≥ 0 and sum to ≤ 1; the rest sits in bills. Gross ≤ 1 in the shorting version too.
- Weights were picked on IS 2020-23 only (pairwise 2% moves), then OOS 2024+ was read once.

## Results (full CAGR / Sharpe / max DD; OOS CAGR / Sharpe)

| Version | Full | OOS | ex-2020 | ex best 10 days | Weights |
|---|---|---|---|---|---|
| 58.1% mix (live, **levered**: stack 1 + shares to 104% + intraday 50%) | 58.1 / 2.98 / −11.3 | 52.7 / 2.72 | 51.7 / 2.93 | 46.4 / 2.75 | |
| Stack alone | 42.1 / 2.56 / −11.0 | 41.1 / 2.40 | 38.2 / 2.45 | 34.3 / 2.29 | stack 100% |
| **Long-only, max Sharpe** | 18.1 / 3.38 / −3.0 | 15.1 / 2.79 | 16.8 / 3.30 | 15.2 / 3.25 | stack 24, shares 16, buyback 4, noise long 38, rsi2 8, BTC sleeve 6, capitulation 4 |
| Long-only, max CAGR at IS Sharpe ≥ 90% of max | 27.9 / 3.17 / −5.3 | 23.3 / 2.75 | 24.9 / 3.05 | 23.4 / 2.95 | stack 42, shares 6, buyback 8, noise long 26, BTC sleeve 16, capitulation 2 |
| **Long-only, max CAGR at IS Sharpe ≥ 80% of max** | 37.5 / 2.92 / −7.3 | 31.5 / 2.67 | 32.2 / 2.83 | 30.6 / 2.66 | stack 60, buyback 10, noise long 6, bull call 2, BTC sleeve 22 |
| Long-only, max CAGR at IS Sharpe ≥ 70% of max | 40.8 / 2.55 / −8.6 | 30.6 / 2.36 | 31.6 / 2.41 | 31.1 / 2.26 | stack 60, bull call 4, BTC sleeve 36 |
| Long-only, max CAGR (no limit) | 41.5 / 1.06 / −35.1 | 17.2 / 0.87 | 24.9 / 1.14 | 6.9 / 0.38 | bull call 42, BTC sleeve 58 (overfit) |
| Long-only, max CAGR at IS DD ≥ −12% | 38.6 / 1.62 / −11.9 | 19.2 / 1.28 | 24.1 / 1.38 | 21.7 / 1.17 | stack 16, bull call 12, BTC sleeve 72 (overfit) |
| **With shorting, max Sharpe** | 13.6 / 4.15 / −1.6 | 9.4 / 3.01 | 12.3 / 3.95 | 12.1 / 4.01 | long-only max-Sharpe set + shell shorts 7, noise short 15, CEF long/short 15, ETF trend 3, short QQQ 1 |
| With shorting, Sharpe ≥ 80% | 26.6 / 3.46 / −3.9 | 18.9 / 2.69 | 23.1 / 3.28 | 23.1 / 3.24 | stack 36, shares 2, buyback 7, BTC sleeve 11, shell shorts 17, CEF long/short 27 |
| **With shorting, Sharpe ≥ 70%** | 31.8 / 3.19 / −4.5 | 23.0 / 2.73 | 27.4 / 3.15 | 26.4 / 2.96 | stack 42, buyback 5, bull call 2, BTC sleeve 18, shell shorts 21, CEF long/short 12 |

## Reading
- Without leverage the trade-off is real. Every mix that raises Sharpe above the stack's 2.56 gives up CAGR.
  - The best OOS CAGR of all is the stack alone: 41.1%. Weights fit on 2024+ alone also pick stack 100% for max CAGR.
  - The 58.1% mix gets its CAGR from leverage: overlays sit on top of a fully invested stack.
- Unconstrained max CAGR (bull call + BTC sleeve) is an IS artefact: 63.9% IS, 17.2% OOS, DD −35%. Rejected.
- Best long-only compromise: Sharpe ≥ 80%, at 37.5 / 2.92 / −7.3 (OOS 31.5 / 2.67).
  - Versus the stack alone: Sharpe +0.36, DD 3.7 points smaller, CAGR −4.6 (OOS −9.6).
  - The OOS gap comes from the BTC sleeve's weak 2024+ (12.9% alone).
- Max Sharpe long-only: 3.38 (OOS 2.79) at 18% CAGR. It needs a large noise band weight (38%), and noise long fell from IS 2.14 to OOS 0.89.
- Shorting adds Sharpe and cuts drawdown, not CAGR. Max Sharpe goes 3.38 → 4.15 (OOS 2.79 → 3.01), DD −1.6%.
  - Most of the gain comes from the CEF long/short sleeve, which died OOS (IS 2.03, OOS −0.24). So the true OOS gain from shorting is small.
  - Shell shorts held up (OOS Sharpe 1.53).
- The weights are unstable between IS and 2024+ fits (the max-Sharpe set moves toward shares, rsi2, capitulation).
  - Treat any one weight set as rough.

## Caveats
- combo_all_X streams (rsi2, CEF, short QQQ, ATM short, FX carry, short VXX, ETF trend) are taken as per $1, as built; their gross was not re-audited.
- Bull call is taken as built.
- The shares-leg cap counts a same-day exit and entry as free: max 23 open days with move, so ≈115% on those days.
- BTC sleeve rules were chosen on the full BTC history.

Not wired live. The live 58.1% mix is unchanged.
