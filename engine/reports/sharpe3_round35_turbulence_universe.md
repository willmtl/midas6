## Sharpe-3 round 35: turbulence gate, ETF universe variants (2026-12-24) — gate robust, honest estimate ~2.8 OOS

Code: `backend/sharpe3_turbulence.py` (after round 34). Round 33's gate (halve p4 the day after turbulence > trailing 252d 90th percentile) with the turbulence computed on three ETF sets; q .9 and gate .5 kept fixed.

| universe | ETFs | hot days | p4 hot-day Sharpe IS / OOS | gated IS / OOS | gated + .5 EY IS / OOS / OOS without 10 best |
|---|---|---|---|---|---|
| 9 sector ETFs | 9 | 13% | 2.76 / 2.32 | 3.03 / 2.72 | 3.16 / 2.83 / 2.40 |
| cross-asset (SPY QQQ IWM EFA EEM TLT IEF HYG GLD USO UUP; one missing in core_candle) | 10 | 12% | 1.57 / 2.18 | 3.22 / 2.70 | 3.35 / 2.79 / 2.35 |
| round 33 (sectors + TLT + GLD) | 11 | 13% | 2.35 / 2.09 | 3.09 / 2.78 | 3.22 / 2.88 / 2.47 |
Ungated p4 + .5 EY: 3.07 / 2.62 / 2.20.

Every universe lowers p4's Sharpe on flagged days in both halves and lifts the blend OOS (2.79-2.88 vs 2.62). Picking the universe on IS would choose cross-asset (IS 3.35), OOS 2.79, so round 33's 2.88 is the lucky end of the range. Honest estimate for the gated blend: ~2.8 OOS (tradable QQQ-hedge version ~2.7-2.8). Still short of 3.
