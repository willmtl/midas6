# Deflated Sharpe of the open leads (2026-12-26)

Follow-up to `dsr_main.md`. Helper `engine/metrics.py: dsr(r, n_trials)`, used by `experiments/dsr/dsr_main.py` and
`experiments/dsr/dsr_leads.py` (output `dsr_leads.txt`). N = 10 / 100 / 1191 (log entries) / 10000. Each mix lead is scored as the
full candidate and as the daily difference candidate minus main: is the improvement more than search luck?

## Results
| lead | candidate Sharpe full / OOS (main 2.85 / 2.61) | difference Sharpe full / OOS | difference DSR N1 / N10 / N100 |
|---|---|---|---|
| GLD 10% always (20% has the same difference Sharpe) | 2.86 / 2.65 | 0.57 / 0.76 | 0.93 / 0.46 / 0.15 |
| BTC legs off while UUP 63d > +2% (refit) | 2.95 / 2.75 | -0.30 / 0.01 | 0.20 / 0.01 / 0.00 |
| main + noise band 0.3 | 2.71 / 2.50 | -1.95 / -1.98 | 0.00 |

Buyback authorization >= 5% of market cap, MOO -> MOC minus SPY, 10 bp, per trade (n 541, mean +51 bp, Sharpe 0.150 per trade):
| part | n | DSR N10 | N100 | N1191 |
|---|---|---|---|---|
| all | 541 | 0.97 | 0.83 | 0.58 |
| OOS 2021+ | 388 | 0.90 | 0.63 | 0.34 |
| all without the top 10 trades | 531 | 0.76 | 0.42 | 0.17 |

Borrow-stress dip: skipped. With n 13-14 no Sharpe test can pass.

## Verdict
- **GLD sleeve: not proven.** The difference series is just GLD over bills (Sharpe 0.57, 2020-26 was a gold bull market). It passes
  only at N = 1 and drops to 0.46 at N = 10. Only about 6 sleeve variants were tried, so the honest N is around 6-10: a coin flip.
  It lifts the main's Sharpe by 0.01. Adopt only as a deliberate diversification choice, not as a found edge.
- **Dollar rule: drop.** It raises Sharpe (2.95 vs 2.85) by cutting the BTC legs and lowering return. The difference has negative
  Sharpe, so the gain is less risk, not an edge, and a +0.10 Sharpe change is well within the spread of about 10 tried dollar gates
  (placebo p ~0.04 before counting them). The difference test fits refit candidates poorly, but nothing here argues for adopting it.
- **Noise band at 0.3: drop as a mix sleeve.** On the adopted main it cuts Sharpe 2.85 -> 2.71 in both halves: with no margin, the
  overlays are cut pro rata to fund it. The earlier "crash hedge" pass was on the old mix.
- **Buyback MOO -> MOC: keep paper-only.** Strong at small N (0.97 at N 10) but 0.83 at N 100 and 0.42 without the top 10 trades. The
  buyback family has about 30 variants in the repo, so it is not proven. The paper log in `buyback_authsize_exec.md` decides.
- **Not done:** no DSR column in the goal-loop judge line. Every mix variant scores 1.000 on the full sample (all are near 2.8), so
  it would never change a verdict. Paired tests on the difference (bootstrap, placebo) remain the right gate for mix changes; use
  `dsr()` on any standalone strategy, and on live returns once there are 2+ years.
