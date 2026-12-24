# Sharpe-3 round 37: hidden Markov regime, volatility change-point, inverse-vol risk budget (2026-12-24)

Script: `backend/sharpe3_regime.py`. Base: four-signal portfolio (p4) with the round-33 turbulence gate, blended with .5 earnings yield (EY).
IS = 2020-03-03..2022, OOS = 2023+. Gates halve p4 on flagged days (known after the close, applied next day).

- **Hidden Markov regime (backlog 7):** 2-state Gaussian on QQQ daily returns, EM fit on 2005-2019 only, forward-filtered.
  States: calm (vol 9%, stay .959) and stressed (vol 25%, stay .929). Gate when P(stressed) > threshold.
- **Volatility change-point (backlog 8):** one-sided CUSUM on standardized log squared QQQ returns (trailing 252d), flag while S > h.
- **Risk budget (backlog 14):** EY weight scaled by trailing vol ratio of gated p4 to EY (equal-risk), vs fixed .5.
- **Half-Kelly per leg (backlog 13):** not testable. `_p4.csv` holds only the total, and Kelly on the total is pure leverage: Sharpe unchanged.

| variant (+ .5 EY) | IS | OOS | OOS no-10-best |
|---|---|---|---|
| p4 + .5 EY | 3.07 | 2.62 | 2.20 |
| turbulence + .5 EY (round 33 reference) | 3.22 | 2.88 | 2.47 |
| HMM p>.5 | 3.01 | 2.52 | 2.05 |
| HMM p>.8 | 3.17 | 2.56 | 2.12 |
| turbulence + HMM p>.8 (best IS) | 3.26 | 2.78 | 2.34 |
| CUSUM k.5 h4 | 3.09 | 2.61 | 2.20 |
| turbulence + CUSUM k.5 h4 | 3.17 | 2.95 | 2.54 |
| turbulence + CUSUM k.5 h8 | 3.25 | 2.85 | 2.44 |
| turbulence + CUSUM k1 h4 | 3.15 | 2.88 | 2.47 |
| inverse-vol EY weight, 63d, c .5 | 3.04 | 2.85 | 2.44 |
| inverse-vol EY weight, 126d, c .5 | 2.69 | 2.88 | 2.47 |

Tails: CUSUM k.5 h4 flags 31% of IS days but only 7% of OOS days. Its 2.95 OOS comes from a handful of 2023+ days, and in sample it ranks below the reference (3.17 vs 3.22).
Picked on IS, the best variant (turbulence + HMM p>.8, 3.26) scores OOS 2.78, below the turbulence gate alone. The HMM marks 59-74% of days as calm, so it is too coarse to add to turbulence.

Verdict: refuted. No regime, change-point or risk-budget layer beats the turbulence gate when the variant is picked in sample. The honest best stays about 2.8 OOS.
