# List 12 #63: hotel RevPAR from rate vs occupancy — BLOCKED

No script run (no data).

## What the test needs
Timestamped U.S. hotel RevPAR, ADR (rate) and occupancy, weekly or monthly with release dates, 2012+; split RevPAR gains into the rate part and the occupancy part; hotelier options (MAR HLT H IHG WH, H/P REITs HST PK) after each release vs shares and vs the hotelier's own earnings.

## Tried / why blocked
- The series is STR / CoStar data (paid); weekly headlines appear in press articles without a machine-readable archive.
- FRED has only price indices (CPI lodging away from home CUSR0000SEHB, PPI hotels) and no occupancy; a CPI-only rule would test the rate half alone.
- Company-reported RevPAR/ADR/occupancy come with earnings, so they are the earnings signal, not an outside lead.

## Unblocks it
- STR/CoStar weekly U.S. performance history (subscription) or a hand-built archive of STR weekly press releases (2015+, dated).
- Cheap partial if wanted: CPI lodging month-over-month surprise vs hotelier 21d returns (rate half only).
