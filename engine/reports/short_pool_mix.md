# Pooled short sleeves (log 216): refuted

Question: does pooling more short events with the stock offering + reverse split (10% stop) sleeve (log 215, mix OOS 3.21 but 2.73 without its
best 5% of trades) add breadth and cut tail dependence? `SETS=... KINDS=raw sharpe3_round44b.py`, reference mix IS 3.17 / OOS 2.82 / no-10-best 2.41.

| pooled sleeve | events | IS-picked w | IS / OOS / no-10-best | without best 5% of events |
|---|---|---|---|---|
| stock offering + reverse split stop + Reg SHO stop + high fee stop | 1968 | 0.5 | 3.28 / 2.80 / 2.39 | 2.71 |
| stock offering + reverse split stop + Reg SHO + auditor | 1427 | 0.9 | 3.55 / 2.46 / 2.07 | (see txt) |
| stock offering + reverse split stop + auditor | | 0.8 | ~3.5 / ~2.4 | 2.22 |

Verdict: refuted. The extra short sets are flat-to-negative OOS on their own and dilute the two working legs; IS-picked weights overfit
(IS 3.5, OOS 2.4). Pooling does not fix the tail dependence. Full output: short_pool_mix.txt.
