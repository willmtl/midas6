## Sharpe-3 round 34: absorption ratio gate on p4 (Kritzman 2011) (2026-12-24) — refuted as a gate; reversed sizing a weak add-on

Code: `backend/sharpe3_turbulence.py` (after round 33). Absorption ratio = share of variance in the top 2 eigenvectors of the trailing 252d covariance of the same 11 ETFs (9 sectors, TLT, GLD). Shift = (15d mean AR − 252d mean AR) / 252d std of AR; "high AR" = shift > s, applied the next day.

As a gate (halve p4 on high-AR days) it fails: p4 earns more on those days in both halves.
| s | high-AR days | p4 Sharpe on high-AR days IS / OOS | gated + .5 EY IS / OOS / OOS without 10 best |
|---|---|---|---|
| .5 | 35% | 3.95 / 3.22 | 2.79 / 2.43 / 1.98 |
| 1 | 23% | 4.42 / 3.76 | 2.80 / 2.47 / 2.02 |
OR-ed with the turbulence gate it also loses to turbulence alone (best + .5 EY OOS 2.78 vs 2.88).

Reversed: size p4 up to u on high-AR days, keep round 33's half weight on turbulent days (turbulence wins when both fire):
| s | u | p4 IS / OOS | + .5 EY IS / OOS / OOS without 10 best |
|---|---|---|---|
| .5 | 1.25 | 3.13 / 2.80 | 3.25 / 2.91 / 2.49 |
| .5 | 1.5 | 3.13 / 2.79 | 3.25 / 2.90 / 2.47 |
| 1 | 1.25 | 3.16 / 2.82 | 3.28 / 2.92 / 2.51 |
| 1 | 1.5 | 3.18 / 2.83 | **3.30 / 2.94** / 2.52 |
Picked on IS: s 1, u 1.5: OOS 2.94 (round 33: 2.88). Weak: the direction was chosen after seeing that the gate failed, the gain is +0.06, and sizing up by 1.5x on option positions is not tradable daily (same upper-bound caveat as round 33). Do not adopt without the QQQ-overlay version and paper trading.
Verdict: absorption ratio refuted as a risk gate (backlog 17); reversed sizing logged as weak, not adopted. Best honest OOS stays 2.88 (gated p4 + .5 EY), tradable 2.78.
