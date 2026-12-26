# Goal rounds 6-7: overlays smaller after VIX term-structure backwardation (2026-12-26)

Scripts: `engine/experiments/swing_wheel/goal_round6.py`, `goal_round7.py`. Raw output: `goal_round6.txt`, `goal_round7.txt`.
- Gate: prior close VIX / VIX3M (FRED VIXCLS / VXVCLS) above a threshold.
- Main objective (max IS CAGR, IS Sharpe >= 3.1), weight bound 1, no margin (overlays cut pro rata above equity).
- Goal rule: full and OOS CAGR and Sharpe, and ex best 10 days, all >= main. Strict rule: the same plus IS.

## Round 6: what to gate
- **Stack** cut while ratio > 0.95 / 1.0 / 1.05: all fail. With a threshold of 1.0 or lower CAGR drops 4-31 points; at 1.05 Sharpe is no better.
- **Overlays** cut: thresholds 0.95 and 1.0 fail (OOS Sharpe up to 2.87, but CAGR -5 to -15).
- **Overlays cut above 1.05: both pass.** x0.5 passes the strict rule. x0 passes the goal rule with the best OOS Sharpe so far (2.93).

## Round 7: neighbours and episodes

| threshold (days on) | x0 | x0.25 | x0.5 | x0.75 |
|---|---|---|---|---|
| 1.00 (7.0%) | no | no | no | no |
| 1.02 (4.6%) | no | no | strict | goal |
| 1.04 (3.4%) | goal | strict | strict | goal |
| 1.05 (2.7%) | goal | goal | strict | strict |
| 1.06 (2.5%) | goal | strict | strict | no |
| 1.08 / 1.10 / 1.15 (1.2-1.9%) | no | no | no | no |

- Thresholds 1.02-1.06 pass 13 of 16 cells. Above 1.08 the cells fall short by small margins: OOS Sharpe 2.75-2.80 vs 2.80.
- At 1.00 the gate is on in ordinary pullbacks, and cutting the overlays there costs their rebounds.
- Bootstrap P(better full CAGR and Sharpe): 42-68% across the passing cells.

**Pick: overlays x0.5 while VIX / VIX3M > 1.05 at the prior close.** It is the centre of the passing band.

| | full CAGR / Sharpe / DD | IS | OOS | ex best 10 days | bootstrap |
|---|---|---|---|---|---|
| main | 67.3 / 2.97 / -12.5 | 77.4 / 3.10 | 55.3 / 2.80 | 2.71 | |
| pick | **69.2 / 2.99** / -13.0 | **79.0 / 3.10** | **57.4 / 2.84** | 2.73 | 68% |

- Weights: shares 0.86 (main 0.72, so 4.3% per trade vs 3.6%), buyback 0.24, bull call 0.04, btc gated 0.20 (0.18), btc 0.20, btc capitulation 0.44.
- No margin.

Episodes, as log gain vs the main (gated days + 10 sessions after):

| episode | gated days | log gain |
|---|---|---|
| total | | +0.076 |
| outside the episodes | | +0.052 |
| 2025-04 | 9 | +0.022 |
| 2020-03 | 23 | +0.004 |
| 2025-03 | 2 | +0.004 |
| 2020-11 | 3 | -0.008 |

- The gain outside the episodes is the mechanism: halving the overlays on backwardation days lets the fit carry a bigger shares leg the rest of the time.
- 5 of 9 episodes are positive.
- Without the best episode (April 2025): +0.054. The gain is not one crash.

Costs and limits:
- Max DD -13.0 vs -12.5.
- Larger single-stock size, 4.3% per trade.
- Rare gate: 2.7% of days, 9 episodes since 2020.
- The bootstrap is moderate (68%), not decisive.

Live: not wired. The gate would halve the target sizes of the shares leg, buyback, bull call and BTC sleeves on days after VIX closes more than 5% above VIX3M. FRED VXVCLS is needed next to VIXCLS.
