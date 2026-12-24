# Holdings a liquidating ETF must sell (List 12, idea 29)

*Blocked: needs a dated list of ETF liquidation announcements with holdings; the funds are usually too small to matter.*

## Idea
Rank constituents by the liquidating fund's disclosed position relative to normal volume; test options on the most
exposed names around the announced liquidation window.

## What was checked
- ETFs that close are almost always small (most under $50M AUM at the announcement). A fund that size holding a
  liquid optionable stock owns a fraction of one day's volume, so the forced selling is not a measurable flow for the
  names that have options.
- The exceptions (a large thematic or single-country fund closing) are a handful of events a year, and their
  holdings are the illiquid names without options.
- No source on disk lists liquidation announcements (SEC 497 supplements) or point-in-time ETF holdings
  (the DB's `sectors/holdings` table is current holdings of sector ETFs, not closing funds).

## What would unblock it
SEC EDGAR full-text search for 497 filings with "liquidat" + fund N-PORT holdings for the last quarter before the
announcement; keep names where position / 20-day ADV > 1 day. Expect very few optionable names to pass.

## Partial result
None; the size argument above says the effect, if any, sits in names without options.
