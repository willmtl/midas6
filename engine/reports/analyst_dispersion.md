# List 11 #5: analyst forecast dispersion — BLOCKED

No script run (no data).

## What the test needs
Point-in-time consensus EPS snapshots per stock (mean, std/high-low, number of estimates) dated as of each trading day or week, 2015+, for a broad universe; then: high dispersion -> lower future returns / higher post-earnings IV crush, IS 2020-23, OOS 2024+.

## Tried / why blocked
- Repo data: EODHD (fundamentals carry only the current consensus, no history of snapshots; no dispersion field), ThetaData (options), FRED, Polygon-style bars: none hold estimate history.
- Free sources (Yahoo/Nasdaq/Zacks pages) show the current snapshot only; scraping forward would take years to build an OOS sample.
- Point-in-time history = I/B/E/S (WRDS/LSEG), FactSet, Zacks history (paid), Estimize (paid API).

## Unblocks it
- Any of: I/B/E/S detail via WRDS, Zacks EPS history, Estimize API.
- Cheap partial: start a daily scrape now of current high/low/count for the stack's names (forward-only OOS).
- Weaker proxy with repo data: dispersion of post-earnings implied move vs realized move. That measures something else, so it was not run as a substitute.
