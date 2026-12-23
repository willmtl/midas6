## Sharpe-3 round 28: every weak stream in one basket (2026-12-23) — refuted

Code: `backend/sharpe3.py` round 28 block. Inputs: every saved candidate stream (`_eq_*.csv`, `_intraday_sig.csv`; level columns converted to returns).
Selection and weights are fitted on IS (2020-03-03..2022) only: keep a stream if it has ≥ 250 IS days (500 cut the 2021+ factor streams), IS Sharpe > 0.3 and |corr with p4| < cap. Each kept stream is scaled to 10% IS vol. Two baskets: equal weight (k picked from a grid on IS), and IS mean-variance (ridge, shrunk toward equal weight).

| Run | Streams kept | Best blend | IS | OOS | OOS minus 10 best |
|---|---|---|---|---|---|
| p4 alone | – | – | 2.95 | 2.53 | 2.10 |
| corr cap .3 | 10 (EY, profitability, composite, 6 mom_pit variants, USO overnight; average pairwise corr 0.29) | p4 + 1.0 mean-variance | 3.01 | 2.58 | 2.14 |
| corr cap .3 | same | p4 + 1 equal weight | 2.84 | 2.45 | 2.00 |
| corr cap .6 | 16 (adds cb_pit, cb_st, reversal 5d, IWM/XLE/XLF overnight; average pairwise corr 0.20) | p4 + 1.25 mean-variance | 2.99 | 2.55 | 2.12 |
| corr cap .6 | same | p4 + 1 equal weight (the IS grid picks k 0) | 2.83 | 2.46 | 2.01 |

Excluded although their IS Sharpe is > 0.8:
- cb_pit (1.12, corr p4 0.44)
- cb_st (0.97, 0.51)
- reversal 5d weekly (1.05, 0.35)
- pre-FOMC (1.21, only 22 days)
- IV cp_spread / iv premium (1.53 / 0.98, only 66 days)

The correlated streams are already in p4's exposure and add little; the short streams have too few days to size on IS.

Verdict: refuted. The weak streams are correlated with each other (0.20-0.29) and with p4; pooling adds at most +0.05 OOS. Best result unchanged: p4 + .5 EY, OOS 2.62.
