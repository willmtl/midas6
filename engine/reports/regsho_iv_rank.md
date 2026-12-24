# Reg SHO events: implied volatility and IV rank of the options (2026-12-24)

Question: are the long puts and the short-plus-call hedge on Reg SHO threshold-list joiners (`regsho_short_borrow.md`)
losing only because the options were bought when IV was high? Do they pay when IV is low against the name's own history?

## Setup
- Events: the 60 long-put events of `regsho_short_borrow_rows.csv` (price >= $10, optionable, 2020+); 45-day legs from `_dte45_rows.csv`.
- Daily ATM IV from the 16:15 EOD chain (`engine.data.chain_eod`, entry year and the year before, fetched for this study and published to the shared store):
  - expiration nearest 30 days (20-60);
  - strike where |call mid - put mid| is smallest;
  - spot from put-call parity (K + C - P), so splits do not matter;
  - IV = mean of the call and put Black-Scholes IVs.
- IV at entry = the join-day close (known before the next-open entry). IV rank = percentile among the prior 252 sessions (>= 60 days of history). IV/RV = entry IV over the 20-day realized vol of the parity spot.
- Script `engine/experiments/regsho_iv_rank.py`; output `regsho_iv_rank.txt`, `_rows.csv`.

## Results
- IV found on 55 of 60 events; IV rank on 44.
- Entry IV median 87% (p10 27%, p90 134%); IV rank median 0.36; realized vol median 97%; IV/RV median 0.86.
- **The options were not expensive against the name's own history.** IV is usually below realized vol (62% of events). The loss comes from the bid/ask spread, not from paying a high IV.

Medians in %. Puts are in % of the premium; stock and call hedge are in % of entry notional.

| Split | Plain short | 30-day ATM put | 30-day 10% OTM put | 30-day 1.15x call hedge | 45-day ATM put | 45-day 1.10x call hedge |
|---|---|---|---|---|---|---|
| IV rank < 0.5 | +1.1 (n 27) | -53.1 (n 29) | -76.6 | -4.7 | -38.5 (n 19) | -4.1 |
| IV rank >= 0.5 | +16.7 (n 13) | -19.3 (n 15) | -21.3 | +1.4 | +10.4 (n 10) | +7.8 |
| IV/RV < 1 | +8.4 (n 30) | -20.5 (n 34) | -63.9 | -2.8 | -21.7 (n 25) | -2.2 |
| IV/RV >= 1 | +5.2 (n 18) | -53.1 (n 21) | -76.6 | -3.6 | -36.7 (n 11) | -4.1 |

- **Low IV rank is the worst bucket, not the best.** It is the reverse of "buy options when IV is low".
  - When IV rank is low, the stock barely falls (plain short median +1.1%), so the puts expire worthless.
  - High IV rank events are the ones where the stock really falls (plain +16.7%).
- **High IV rank does not hold up out of sample:**
  - 30-day ATM put: IS +33.3 (n 7), OOS -28.0 (n 8); without the single best trade, -28.0.
  - 45-day ATM put: IS +48.0 (n 4), OOS -20.5 (n 6).
  - Call hedge, high IV rank: IS +0.6, OOS +1.4; without the best trade -2.8. That is flat.
- IV/RV < 1 halves the put loss (-20.5 vs -53.1). It is still negative in IS (-44.1), and only one OOS cell is positive: 45-day ATM put +17.3, n 13.

## Verdict
Refuted. IV rank and IV/RV do not turn the Reg SHO options positive in both halves:
- Low IV rank is the worst bucket.
- High IV rank is positive only in IS, on n 4-7.
- The options are cheap against realized vol. The cost is the spread and the fact that the stock's median drop is small.

## Caveats
- IV is from the 16:15 EOD mid; the trades used 15:50 quotes.
- n is small (10-29 per bucket). The 252-day IV history is missing for 11 events (new listings).
- IV rank uses the nearest-30-day expiration only. There is no term-structure or skew test.
