# Global liquidity and the dollar (Fidelity chart, Reddit r/Beat_the_benchmark, 2026-12-24)

## Claim
Jurrien Timmer's Fidelity chart (data as of 2026-12-20): global M2 growth is down to +5.4% y/y in both USD and local currency, and the DXY has rallied to 106.7. The post reads this as liquidity being the main threat to the bull market.

## Verdict: already tested, refuted as a timing signal. No new run.
Each part of the chart has been tested before:
- **Dollar trend.** `dollar_regime.py` (RESEARCH_LOG "Intermarket timing", 2026-12-15) covers 1974+ Nasdaq. USD < SMA200 gets Sharpe 0.74, against 0.84 for the Nasdaq's own SMA200 rule. All SMA lengths and 3/6/12-month dollar momentum are at or below plain trend. The rule fails in 2010-16, and its 2022+ strength comes from a single episode.
- **M2 growth.** `fed_liquidity.py` (2026-12-15): the sign is wrong in 1972-94 and unstable afterwards. Refuted.
- **Fed net liquidity.** WALCL - TGA - RRP, 4-week change: weak lead, and the sign flips after QE. As a wheel put-leverage switch it adds CAGR (+3.2 pt OOS) but does not improve Sharpe. CAGR-only candidate, not adopted.
- **Dollar sleeve.** UUP call spreads (`uup_dollar_sleeve.md`): refuted.

Global M2 in USD is roughly local-currency M2 times the inverse dollar, so it mixes the two refuted inputs above. The FMR series is proprietary, so an exact replica would need an IMF/central-bank M2 panel and FX data. We have not built one; the expected value is low given the parts.

## Current reading (context only, not a signal)
A rising DXY together with decelerating M2 matches the 2022 setup, which is the one episode where the dollar rule helped. A single episode is not evidence (no-average-verdicts rule).
