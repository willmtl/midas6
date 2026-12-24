# Wait for the opening chain to fill vs a fixed opening entry (List 12 #2)

Code: `engine/experiments/list12_exec/intraday.py`. Data: chain5m QQQ 5-minute snapshots 2020-2026.

**Test.** Firm strike = bid > 0, ask > bid, spread <= max(10% of mid, $0.05), within 3% of spot. "Ready" = first
snapshot from 09:35 with >= 90% of the firm count at 10:30. The 0.20 |delta| put (3-12 DTE) sold at the bid at 09:35
(fixed) vs at the ready snapshot (wait), held to expiry; the move missed while waiting is in the price.

**Result.** 2210 days. The chain is ready at 09:35 on 93.0% of days; median firm strikes within 3% are 22 at 09:35 and
22 at 10:30.

| wait minus fixed, per $100 strike | n | q10 | q50 | q90 | win | mean |
|---|---|---|---|---|---|---|
| days not ready at 09:35, IS | 23 | | +0.046 | | | +0.22 |
| days not ready at 09:35, OOS | 132 | | -0.005 | | 38% | -0.026 |

All days: median 0 in both periods (93% of days pick the same quote). Half-spread saved by waiting, OOS days not
ready: median $0.0008 per $100 strike.

**Verdict: refuted.** QQQ's chain is full by the first snapshot; waiting saves almost no spread and the OOS median is
slightly negative. The live wheel sells at 15:50 anyway, so this only matters for any future opening entry.
