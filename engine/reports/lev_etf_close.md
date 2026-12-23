# TQQQ/SQQQ (leveraged-ETF) rebalance into the close

**Idea:** Leveraged ETFs must trade in the direction of the day's move near 16:00, so the last-30-minute move might continue the day's move, scaling with |move|.

**Test:** `engine/experiments/lev_etf_close.py`, output in `lev_etf_close.txt`. QQQ raw 5m bars, 1966 sessions 2019-2026. r1 is the move from the prior close to 15:30. The test signs the 15:30→close (and 15:35→close) move by the sign of r1 and buckets by |r1|.

**Result:**
- No bucket has |t| > 1.1.
- |r1| 0-0.5%: +0.8 bp.
- |r1| ≥ 3% (n78): +0.8 bp mean and +3.0 median for 15:30→close; +1.9 / −0.6 for 15:35→close. The OOS sign flips.
- The effect does not grow with |r1|, although rebalance demand does.
- A 0DTE QQQ debit spread costs several bp of spot.

**Verdict:** Refuted at the underlying, so no options were priced (no ThetaData).
