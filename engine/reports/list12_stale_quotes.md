# Synchronized quotes: score only refreshed quotes (List 12 #1)

Code: `engine/experiments/list12_exec/intraday.py` (run with `run.sh intraday.py`). Data: chain5m QQQ 5-minute NBBO
snapshots 2020-2026, spot = QQQ 5-minute bar close at the snapshot, settled on the raw close at expiry.

**Test.** The wheel put (expiry 3-12 DTE, 0.20 |delta|, spread <= max(10% of mid, $0.05)) picked at 15:50. A quote is
stale when its bid and ask are unchanged from 15:45 while delta x the spot move since 15:45 is worth more than $0.01.
Snapshots carry no quote timestamp, so "unchanged while the stock moved" stands in for "not refreshed" (biased toward
more stale). P&L per $100 of strike, sold at the bid, held to expiry.

**Result.** 2194 picks; the pick is stale on 0.5% of days; median share of firm OTM puts stale per day 0.0% (q90 1.8%).

| P&L per $100 strike | IS n | IS q50 | IS win | IS mean | OOS n | OOS q50 | OOS win | OOS mean |
|---|---|---|---|---|---|---|---|---|
| all picks | 1206 | 0.309 | 88.0% | 0.155 | 988 | 0.296 | 87.0% | 0.072 |
| fresh only | 1198 | 0.309 | 88.1% | 0.160 | 985 | 0.295 | 87.1% | 0.073 |
| stale only | 8 | 0.099 | | -0.59 | 3 | | | |

**Verdict: refuted, no effect.** Stale QQQ quotes are rare at 15:50; dropping them moves the IS mean by +0.005 per $100
and the OOS tails not at all. The stale sample (11 days) is too small to say anything about it. No filter needed.
