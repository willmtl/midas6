# List 12 #61: homebuilder cancellation rates — BLOCKED

No script run (no data).

## What the test needs
Per-builder quarterly cancellation rate (cancellations / gross orders) with its release date, 2010+, for DHI LEN PHM NVR TOL KBH MTH TMHC MDC; split builders whose cancellation rate rose from those whose net orders slowed with a flat cancellation rate; control for the 30-year mortgage rate change (FRED MORTGAGE30US) and the stock's earnings-day gap; put/call spreads entered after the report vs shares.

## Tried / why blocked
- Repo data: EODHD fundamentals, SEC companyfacts XBRL, Polygon bars, ThetaData chains. Cancellation rate is not an XBRL tag: builders print it in the press release / MD&A text, each in its own wording ("cancellation rate", "cancellations as a percentage of gross orders", NVR's "cancellation rate" table), some only on the call.
- Census new-home data (FRED HSN1F, NHSUSPEC) has no cancellation series; it would only proxy the industry, not the per-builder split the idea needs.

## Unblocks it
- A per-builder parser over 8-K exhibit 99.1 press releases from EDGAR (2010+, ~40 quarters x 9 builders = ~360 numbers), with spot checks; or a vendor KPI dataset (Visible Alpha, Daloopa).
- Then: ~360 builder-quarters, event = report date, IS 2010-2019, OOS 2022+.
