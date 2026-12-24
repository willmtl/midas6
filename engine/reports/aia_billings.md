# List 12 #66: architecture billings ahead of construction spending — BLOCKED

No script run (no data).

## What the test needs
AIA Architecture Billings Index (ABI, monthly since 1995, with release dates) and Census construction spending (FRED TTLCONS, nonresidential TLNRESCONS); signal = ABI above 50 and rising while construction spending growth still lags; spreads on building-product suppliers (VMC MLM EXP OC BLDR TREX AWI) vs shares and vs a construction-spending-only rule.

## Tried / why blocked
- ABI history is not on FRED or any free API; AIA posts monthly PDF/press releases (and paid "ABI data" downloads for members). No machine-readable archive in the repo.
- The construction-spending half is on FRED; without ABI the idea reduces to a construction-only rule, which is the control, not the test.

## Unblocks it
- AIA ABI history file (AIA membership / purchase) or a dated hand transcription of the monthly ABI releases (~120 numbers for 2015-2026).
- Then: monthly events, entry the session after the ABI release, IS 2010-2019, OOS 2020+.
