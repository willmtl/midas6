# BTC-QQQ downside correlation rising: IBIT puts vs QQQ puts vs a smaller BTC sleeve (List 12 #97, 2026-12-24)

Script `engine/experiments/list12_btc/downside_corr.py`. Data: IBIT 15:50 chains (2024-11-19 -> 2026-12-22), QQQ 15:50 chains
(shared cache store), yfinance closes.

**Setup**: a book per $100 of 85 QQQ + 15 IBIT (the BTC sleeve). Each hedge has the same monthly budget, 0.3% of the book, set on
the first session of each month:
- IBIT 90% put, ~35 DTE (buy at ask, mark at mid, intrinsic at expiry);
- QQQ 95% put, ~35 DTE;
- smaller BTC: IBIT cut from 15 to 10.
Regime: 60-day correlation of IBIT and QQQ returns on QQQ down days; "rising" = more than 0.1 above its level 20 sessions earlier.
Scored on days when both IBIT and QQQ fall (168 of 524 days, 54 of them in the rising regime). Options exist only from 2024-11,
so there is no IS split.

**Result** (hedge P&L per $100 book; % = share of the book's loss on those days):

| hedge | both fall, rising regime | both fall, other | all days | worst 5 both-fall days | months positive |
|---|---|---|---|---|---|
| IBIT 90% put | +8.89 (9%) | +7.78 (6%) | +2.25 | 10% | 31% |
| QQQ 95% put | +7.57 (7%) | +7.42 (6%) | -5.69 | 10% | 8% |
| smaller BTC (15 -> 10) | +8.39 (8%) | +12.21 (9%) | +2.29 | 6% | 54% |

Book loss on both-fall days: -101.16 in the rising regime, -133.64 otherwise.

- The rising-correlation regime barely changes the ranking. Each hedge covers 6-10% of the both-fall loss in either regime.
- QQQ puts cost the most over all days (-5.69) for coverage similar to the IBIT puts on the worst days.
- IBIT puts finish positive overall (+2.25) only because of BTC's 2026 decline: 31% of months positive, so a right-tail payoff.
  A smaller BTC sleeve is also ahead over this window for the same reason.

**Verdict**: **refuted** as a regime signal. Rising downside correlation does not pick out a better hedge. On days both fall, an
equal budget in IBIT puts, QQQ puts or a smaller BTC sleeve covers a similar 6-10% of the loss. QQQ puts are the most expensive
way to get it. If the BTC sleeve needs a hedge, cutting its size or buying IBIT puts beats buying more QQQ puts. Caveat: one
two-year window that includes a BTC bear market.
