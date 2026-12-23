# SPAC trust arbitrage (long only) — REFUTED

Script: `engine/experiments/swing_wheel/spac_trust_arb.py`. Sharpe-4 search, untested idea #1 from the subagent sweep.

Data: cached Polygon grouped daily bars 2017-01 to 2026-12 (delisted names included). No trust or vote data.
SPAC common = ticker with both a `<T>U` unit and a `<T>W` warrant sibling (980 names); still pre-merger while its unit traded in
the last 5 sessions; entry also needs $200k/day traded and 60-day vol < 0.5%/day. Buy below D, sell at >= X or outside 9.0-10.6.
Equal weight (max 5%/name), idle cash at bills, 20 bp/side. Columns: CAGR / Sharpe / maxDD, ex = excess-over-bills Sharpe.

| D / X | names held (median) | invested | alone all | ex: 2017-19 / IS 2020-23 / OOS 2024+ (alone) | corr to stack | stack + 1x excess, ex Sharpe |
|---|---|---|---|---|---|---|
| 9.90 / 10.05 | 4 | 33% | -2.57 / -2.01 / -33.05 | -11.36 / -2.70 / -5.00 | 0.04 | 1.94 (stack 2.18) |
| 9.80 / 10.00 | 1 | 26% | -1.26 / -1.27 / -26.62 | -10.32 / -3.15 / -0.22 | 0.03 | 2.01 |
| 9.95 / 10.10 | 6 | 38% | -3.15 / -2.12 / -34.35 | -11.33 / -2.26 / -7.45 | 0.05 | 1.90 |

Optimistic upper bound (held daily losses floored at -3%, as if every merger-day crash were redeemed at trust), D=9.80 X=10.00:
gross of cost excess +1.50%/yr, Sharpe 1.77 (2017-19 2.23, IS 2.19, OOS 0.81); costs 5.05%/yr (equal-weight rebalancing churn).

Verdict: the gross edge matches the literature (~bills + 1.5%, Sharpe ~2 before 2022, fading OOS) but is far below the 3.2 needed;
cost/churn and merger-day crashes (EJFA -43%, PCCT -32%) make it negative. Every stack blend is below the stack.
Earlier bugs fixed in the run: a 250-day unit window kept de-SPACed stocks; unit-only matching caught leveraged ETFs (MSTU-type).
