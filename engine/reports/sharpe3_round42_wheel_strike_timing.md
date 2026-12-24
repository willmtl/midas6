# Sharpe-3 round 42: ITM covered call, semivariance delta, skew timing, conformal strike, meta-labeling (2026-12-24) — refuted

Scripts: `engine/experiments/sharpe3_wheel_items2.py` (live QQQ wheel variants, lev 1, cached 15:50 chains; writes `_wheel_r42.csv`),
`backend/sharpe3_round41.py _wheel_r42.csv` (swaps the wheel leg inside the four-signal portfolio, then the round-33 turbulence gate and + .5 earnings yield).
Backlog 4, 11, 12, 24, 25.

- 4 ITM covered call: call delta .65 / .75 instead of .50 on assigned shares.
- 12 semivariance delta: trailing 21d downside / upside semivariance (shifted) above its IS median: 0.15-delta put, else 0.25.
- 11 skew steepening: 7d put IV at 0.20 delta minus 0.50 delta; sell only on days it rose (or only on days it fell) vs the prior session.
- 25 conformal strike: strike = spot × (1 + 10% quantile of trailing 252 vol-normalized 5-session returns × current 21d vol).
- 24 meta-labeling: logistic on 5d return, 21d vol, VXN; label = next 5 sessions > -2.5%; fit on IS (weights .22 / -.27 / .14, weak); sell only where p > IS 30th percentile.

| wheel | wheel IS | wheel OOS | p4' IS | p4' OOS | + turbulence + .5 EY IS | OOS | OOS no-10-best |
|---|---|---|---|---|---|---|---|
| live | 1.73 | 1.83 | 2.83 | 2.57 | 2.98 | 2.91 | 2.50 |
| call delta .65 | 1.59 | 1.80 | 2.79 | 2.55 | 2.94 | 2.88 | 2.47 |
| call delta .75 | 1.58 | 1.75 | 2.81 | 2.52 | 2.98 | 2.83 | 2.43 |
| semivariance delta | 1.71 | 1.39 | 2.82 | 2.29 | 3.04 | 2.59 | 2.15 |
| skew steepening only | 1.03 | 1.56 | 2.21 | 2.38 | 2.57 | 2.75 | 2.34 |
| skew flattening only | 1.14 | 1.46 | 2.28 | 2.37 | 2.61 | 2.64 | 2.20 |
| conformal strike | 1.42 | 1.61 | 2.59 | 2.44 | 2.77 | 2.80 | 2.38 |
| meta-label | 1.39 | 1.65 | 2.61 | 2.49 | 2.80 | 2.81 | 2.39 |

Bug caught: the first conformal run scaled the 5-session quantile by √5 twice (strikes ~2× too far OTM): wheel OOS Sharpe 4.02 on 1.6% vol
and ~6%/yr return vs the live 14% vol, 12-36%/yr. Year split exposed it; fixed and rerun (row above).

Verdict: refuted. No variant beats live OOS; the only IS winner (semivariance delta, 3.04) loses .32 OOS. Skew-change timing cuts trades
in both directions with no edge either way. Backlog 4, 11, 12, 24, 25 closed.
