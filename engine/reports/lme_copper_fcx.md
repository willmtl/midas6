# FCX call spreads on LME copper warehouse draws (List 7 #4, 2026-12-23): BLOCKED

**Idea.** Buy FCX call spreads when LME copper stocks fall at several warehouses at once, using the publication lag.
Control: a copper price breakout alone.

**Why blocked.** None of our sources (Polygon, EODHD, ThetaData options-only, FRED) has LME warehouse stocks.
- LME publishes daily stocks by location only to members and data subscribers. The free page shows today's total and no
  history.
- FRED has only the monthly copper price (PCOPPUSDM), which has no warehouse detail.
- Without the per-warehouse series the "several at once" trigger cannot be built.
- The copper-breakout control on its own is not the idea, so it was not run.

**What unblocks it.**
- An LME data subscription, or an archive of daily warehouse stock reports (Westmetall publishes a free daily total-stock
  history; it has no per-location split).
- With the totals only, a weaker version can run: FCX vs a CPER breakout after large one-day total draws, with T+1
  publication.

Partial result: none.
