# Linked complete option spreads as a QQQ flow signal (List 7 #8, 2026-12-23): BLOCKED (data)

**Idea.** Does opening put-spread demand (linked complex orders) help the next QQQ wheel decision? Benchmark: ordinary
put volume.

**Why blocked.**
- Identifying linked legs and opening vs closing needs Cboe execution-level data with complex-order flags (Cboe
  DataShop "Open-Close" / "Trade data with complex order flags"), which is paid.
- ThetaData Standard (our tier, see memory thetadata-tier) has NBBO quotes and EOD volume, with no trade condition codes
  for multi-leg orders and no opening/closing flag.
- Ordinary put volume on its own is only the benchmark.

**What unblocks it.** A Cboe DataShop Open-Close subscription for QQQ, or ThetaData Pro trade data with condition codes
(multi-leg conditions 130-140). Then:
1. Build daily QQQ net opening put-spread volume.
2. Test whether its z-score predicts the 7-day QQQ path that matters to a 0.20-delta put (breach rate, P&L), against
   put-volume z-score, IS 2020-23 / OOS 2024+.

Partial result: none.
