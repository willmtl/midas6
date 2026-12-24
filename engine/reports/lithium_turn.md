# List 12 #56: lithium price turning up with shipment volume, calls vs price-only (blocked)

## What was tried
- Looked for a daily or weekly lithium price history on disk and from free sources: nothing on disk (DATA.md; FRED has no lithium carbonate or hydroxide series); the CME lithium hydroxide future (LTH) and the SMM / Fastmarkets / Benchmark spot assessments are licensed; the Wuxi/GFEX lithium carbonate future history is not free in bulk.
- Shipment volume: Chile customs (export tonnage by month) and Australian spodumene shipments exist only as press summaries, not as a series.
- Option side: chain_eod has no ALB, SQM, LAC or LIT chains (only GLD, SLV, UNG, USO, XLE, XOP among commodities), so the options-liquidity question cannot be checked either.

## Why blocked
No price history and no volume history, so neither the signal nor its price-only control can be built.

## Partial result
None.

## Would unblock
- A GFEX lithium carbonate daily futures history (Chinese vendor) or CME LTH settles (DataMine).
- Chile Aduanas monthly lithium carbonate export tonnage, scraped as a series.
- ThetaData chains for ALB/SQM/LIT (key is options Pro since 2026-12-24, but flat files only start 2026-12-17; history needs per-contract requests).
