# Sharpe-3 round 43: rebuilt legs: calendar vol-of-vol gate, broken-wing butterfly, deep-ITM call, sticky strike (2026-12-24) — refuted

Scripts (cached chains, no fetch): `engine/experiments/sharpe3_legs_r43.py` (ttt_stack_legs prelude; calendar and hedge rebuilt),
`engine/experiments/sharpe3_itm_call.py` (deep-ITM call overlay on share-held days), `engine/experiments/sharpe3_wheel_items2.py`
(sticky strike variant). Each variant is a wheel-equivalent column (live wheel leg + new leg - live leg) swapped into the four-signal
portfolio by `backend/sharpe3_round41.py <csv>`, then the round-33 turbulence gate and + .5 earnings yield. Backlog 2, 3, 9, 10.

- 9 vol-of-vol gate: no new weekly double calendar when the 21d std of daily log VXN changes (shifted) is above its IS q quantile.
- 2 broken-wing put butterfly in place of the monthly 2/8% put spread (take 4x): long lo, 2x short mid, long far, monthly + 3% re-strike days, no take profit;
  the plain put spread without take profit as control.
- 3 deep-ITM call: on share-held days hold equal-delta ~0.80 delta ~60 DTE calls instead (rolled under 21 DTE), half-spread + $0.65 a contract
  each way, freed cash at the T-bill. shortcut: share count = wheel equity / spot at entry. Overlay annual return IS -1.2%, OOS -1.9% (823 held days).
- 10 sticky strike: after a down close, sell the strike the 0.20 delta pointed at the session before (closer to the money).

| variant | p4' IS | p4' OOS | + turbulence + .5 EY IS | OOS | OOS no-10-best |
|---|---|---|---|---|---|
| live | 2.83 | 2.57 | 2.98 | 2.91 | 2.50 |
| calendar vol-of-vol gate q.7 | 2.85 | 2.41 | 3.04 | 2.77 | 2.35 |
| calendar vol-of-vol gate q.8 | 2.81 | 2.41 | 2.99 | 2.76 | 2.35 |
| calendar vol-of-vol gate q.9 | 2.78 | 2.55 | 2.96 | 2.87 | 2.47 |
| butterfly 2%/5%/10% | 2.21 | 2.35 | 2.40 | 2.73 | 2.30 |
| butterfly 2%/6%/12% | 2.34 | 2.42 | 2.53 | 2.81 | 2.39 |
| butterfly 3%/6%/12% | 2.26 | 2.37 | 2.46 | 2.75 | 2.33 |
| put spread, no take profit (control) | 2.89 | 2.50 | 3.05 | 2.82 | 2.41 |
| deep-ITM call for shares | 2.70 | 2.43 | 2.87 | 2.75 | 2.34 |
| sticky strike after down days | 2.02 | 2.59 | 2.28 | 2.92 | 2.52 |

Verdict: refuted. IS winners (vol-of-vol gate q.7 3.04, no-take-profit spread 3.05) lose OOS; the butterfly caps the crash payoff the hedge
exists for; the deep-ITM call pays more extrinsic than the freed cash earns; sticky strike ties OOS but is far worse IS, so it would never be picked.
Backlog 2, 3, 9, 10 closed. Every backlog item testable on disk is now tested; only 5 (variance-swap replication) waits on ThetaData.
