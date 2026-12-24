# ETHA call spread only when ETH leads BTC vs simple ETH trend vs IBIT spread on the same dates (List 12 #92, 2026-12-24)

Script `engine/experiments/list12_btc/eth_spreads.py` (spread sleeve from `opts.spread_leg`). Data: ETHA and IBIT 15:50 chains
(ThetaData; ETHA options listed 2025-04, chains to 2026-12-21), yfinance ETH-USD / BTC-USD / ETHA closes.

**Setup**: signals on the prior close.
- ETH trend: ETH > its close 20 days ago.
- ETH leads BTC: ETH trend AND the ETH 20-day return is above the BTC 20-day return.

Each spell is held three ways:
- ETHA shares.
- ETHA spread sleeve: 10% of capital in ~45 DTE 100/110 call spreads (buy at ask, sell at bid, exit floored at intrinsic, roll at
  7 days left), 90% in bills.
- The same IBIT spread sleeve on the same dates.

yfinance ETHA is adjusted for a later reverse split and the chain is not, so the ETHA spot for strikes comes from put-call parity
at the nearest expiry (closes used only for share returns). Split: 2025 (first half) vs 2026 (second half); no data before
2025-04.

**Result** (sum of spell returns; worst / best spell):

| signal | spells | ETHA shares | ETHA spread sleeve | IBIT spread sleeve |
|---|---|---|---|---|
| ETH leads BTC | 25 | +68.4% (worst -10.1%, best +51.3%, without best +17.2%) | -33.5% (worst -6.5%, win 28%) | -6.6% |
| ETH trend | 30 | +102.1% (worst -10.1%, best +67.7%, without best +34.4%) | -41.0% (worst -6.5%, win 24%) | +25.2% |

By year (ETHA shares / ETHA spreads / IBIT spreads):
- ETH leads BTC: 2025 +61.7% / -18.2% / -11.1%; 2026 +6.8% / -15.2% / +4.4%.
- ETH trend: 2025 +92.8% / -26.9% / +12.8%; 2026 +9.4% / -14.0% / +12.3%.

- The "ETH leads" filter cuts spells from 30 to 25 and removes winners: shares without the best spell +17% vs +34% for the plain
  trend. It is worse in both years.
- ETHA spreads lose in every cut. Bid/ask is 25-50% of the spread value (e.g. a 32/36 spread at 205 ask / 102 bid). Many 1-3 day
  spells pay it twice, and the one big rally (2025-07 to 2025-09, shares +51%) gave the spread sleeve only +6%.
- Shares carry the whole edge in one spell (2025-07-10 to 2025-09-02). 2026 is flat.

**Verdict**: **refuted**. ETHA call spreads lose money under both signals (-34% / -41%), while shares or the IBIT spread on the
same dates do better. ETH leading BTC does not improve on simple ETH trend: it is worse in both years. If ETH exposure is wanted,
use shares on simple trend. Even that edge rests on one 2025 rally. Caveat: 20 months, 25-30 spells, mostly 1-3 day whipsaws.
