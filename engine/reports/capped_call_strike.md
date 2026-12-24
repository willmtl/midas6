# Listed options near a disclosed capped-call strike (List 7 #5, 2026-12-23): BLOCKED (scope / data build)

**Idea.** After a convertible prices with a capped call, the dealer's hedge sits around the cap and strike prices.
Compare listed options at those strikes with adjacent strikes, and with deals that have no capped call, net of bid/ask.

**Why blocked.**
- Strike and cap prices appear only in 8-K / press-release text (for example, "cap price of $X, a 100% premium").
  We have no structured deal table.
- Building one means parsing EDGAR 8-K items 1.01/8.01 for every convertible since 2020 (several hundred deals).
- Each deal also needs the issuer's whole option chain around the dates from ThetaData.
- The shared limit of 4 ThetaData sessions makes several hundred chain pulls a multi-hour job, competing with other
  agents.
- The expected effect is a pin or a vol-surface kink of a few cents, and the idea itself asks whether it survives
  bid/ask. That makes the cost high and the prior low.

**What unblocks it.**
- A deal table (EDGAR full-text search for "capped call" with the cap price extracted; the repo's EDGAR full-index helpers
  in `engine/experiments/activist_13d.py` cover the filing lists).
- Then ThetaData `chain_eod` per issuer for days 0-20 after pricing.
- Test first whether the IV and open interest at the cap strike differ from adjacent strikes before any trade.

Partial result: none.
