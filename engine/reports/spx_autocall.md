# List 11 #9: SPX around clustered autocall dates — BLOCKED

No script run (no event set).

## What the test needs
Observation dates, autocall barriers (usually 100% of initial level) and notional for SPX-linked autocallable notes at scale. Then: dealers' hedge (short gamma / vanna near the barrier) on the days many notes observe near the barrier. Test SPX/SPY close-to-close and 15:30-16:00 move plus realized vol on cluster days vs others, IS 2020-23, OOS 2024+.

## Tried / why blocked
- Terms live in SEC EDGAR 424B2 pricing supplements: tens of thousands per year across ~15 issuers, free-text HTML/PDF with inconsistent tables. Parsing observation schedules + barriers + size reliably is a project of its own; a partial sample would miss most notional.
- Most of the autocall flow tied to SPX is in Korean ELS and Japanese/European notes (KOSPI200/SX5E/NKY often bundled with SPX). It is not in EDGAR, and the KSD only publishes aggregates.
- No vendor dataset on disk (aggregates exist from Bloomberg SRP / StructuredRetailProducts.com, both paid).

## Unblocks it
- SRP or Bloomberg structured-notes data.
- A 424B2 parser restricted to the top 3-4 US issuers (JPM, GS, MS, Citi), using the EDGAR full-text search `"autocallable" "S&P 500"`. Collecting observation dates and notional is feasible, but takes days.
- Cheaper proxy: test the monthly/quarterly anniversary days of big SPX drawdown-recovery levels. That is weak, so it was not run.
