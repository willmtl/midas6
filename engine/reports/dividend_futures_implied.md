# Index option implied dividends vs CME dividend futures (List 12, idea 81)

## Idea
Back out the dividends priced into SPY/SPX option forwards (put-call parity on synchronized quotes, financing at the bill rate) and compare them with listed CME S&P 500 dividend futures. Test whether gaps survive synchronized prices and financing costs.

## Status: blocked
- No CME dividend futures history on disk or in any configured feed (Polygon, EODHD, ThetaData, FRED). DATA.md lists no futures source.
- The option side can be built: `chain_1550/SPY` (15:50 quotes) plus SPY 1m bars for a synchronized spot, FRED `DGS3MO` for financing, Polygon `dividends/SPY` for realized payouts. That gives implied minus realized dividends, not implied minus futures. This half was not run: this fork's worktree has no Python with pandas and could not reach `deck-stack exec`.

## What would unblock it
- CME dividend futures settlements (CME DataMine, or Barchart / Databento CME Globex `SDA`/`SDI` history).
- Then: daily implied dividend from the 3-6 nearest SPY ATM pairs at 15:50 vs the dividend future covering the same window; trade only gaps beyond the round-trip cost of a box/conversion.

## Partial result
None yet.
