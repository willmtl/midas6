# List 12 #60: Cattle on Feed placements and weights as forward supply, nearby vs deferred cattle options (blocked)

## What was tried
- The USDA NASS Cattle on Feed report (monthly placements, marketings, on-feed by weight class) is free on ESMIS, so the signal side can be built.
- The trade side cannot: live and feeder cattle futures by contract month and their options are CME products; CME is unreachable and DataMine is paid. Yahoo serves only continuous LE=F / GF=F front contracts, so no nearby vs deferred spread. There is no cattle ETF with listed options (COW is an ETN with no option chain); chain_eod has no meat-packer chains either.

## Why blocked
No per-contract cattle futures or option history, so the nearby vs deferred spread the idea trades does not exist on disk.

## Partial result
None. A front-contract-only drift test would ignore the spread the idea is about, so it was not run.

## Would unblock
- CME DataMine LE/GF settles by contract month plus option settlements (or Barchart per-contract history).
- With that, the signal is the placements surprise vs the pre-report analyst average (the average is published by Reuters/Urner Barry; not free either, a seasonal norm would be the fallback).
