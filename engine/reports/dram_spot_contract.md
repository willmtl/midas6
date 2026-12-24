# List 12 #69: spot vs contract DRAM divergence for MU options — BLOCKED

No script run (no data).

## What the test needs
Dated daily DRAM spot prices (e.g. DDR4/DDR5 8Gb/16Gb) and monthly contract prices with release dates, 2012+; test whether one series leads the other and whether MU options after the release (net of costs and the stock's first move) capture it.

## Tried / why blocked
- Both series are TrendForce / DRAMeXchange (paid; free site shows only the latest table, no archive). Repo has no memory-price data.
- FRED has PPI for semiconductors (PCU33443344) and import prices: monthly, broad, not DRAM-specific; using it would test a different signal.
- Headline numbers appear in TrendForce press releases, but a dated archive would have to be hand-built.

## Unblocks it
- TrendForce/DRAMeXchange history (subscription), or a dated transcription of monthly TrendForce contract-price press releases plus a forward daily spot scrape.
- Then: monthly events, IS 2014-2021, OOS 2022+; first check spot-vs-contract lead/lag on the price series alone before touching options.
