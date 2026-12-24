# Bridge put when the monthly QQQ hedge (H) can't fill

**Idea:** If the monthly H put spread (2%/8% OTM) doesn't fill, hold a single put at the H long strike until it does.

**Test:** `engine/experiments/hedge_bridge_put.py`, output in `hedge_bridge_put.txt`.
- Uses the 161 historical H open days from `stack_orders.parquet`; 158 have prices in the cached 15:50 QQQ chains (2020-2026). No fetch was needed.
- Assumes the spread fills k sessions late.
- **Missed:** the gain the spread would have made from d to d+k (bought at ask/bid on d, marked at mid on d+k).
- **Bridge:** a put at the long strike on the first expiry ≥ d+k, bought at the ask on d and sold at the bid on d+k.
- All figures are in bp of hedge notional.

**Result:**

| delay k | missed H gain | bridge P&L | bridge cost | bridge − missed |
|---|---|---|---|---|
| 1 | −7.6 (t −3.35) | −5.8 | 21 bp | +1.8 (t 0.86) |
| 2 | −6.7 | −8.3 | | −1.6 |
| 3 | −3.9 | −4.7 | 42 bp | −0.8 (t −0.18) |
| 5 | −9.8 | −14.3 | 66 bp | −4.6 (IS −9.5, OOS +3.2) |

The tails are what matter:
- QQQ ≤ −2% windows at k=5 (n31): the missed gain is +96 bp and the bridge makes +143 bp (IS +131, OOS +175).
- The worst k=5 window was QQQ −12%: missed +303 bp, bridge +992 bp.
- The bridge covers more than the missed spread in down windows. It costs only about 1-5 bp more than the missed carry.

**Verdict:** Works as an operational rule. When the H spread hasn't filled by the close, buy the long-strike put as a bridge and close it when the spread fills.

**Unknown:** How often H actually fails to fill. That needs live order logs.
