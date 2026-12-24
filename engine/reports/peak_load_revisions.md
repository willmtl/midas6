# List 12 #65: regional peak-load forecast revisions — BLOCKED

No script run (data not reachable as revisions).

## What the test needs
Successive vintages of regional peak-load forecasts (e.g. ERCOT / PJM 7-day load forecasts issued each morning), so a revision = today's forecast for day D minus yesterday's for day D; generators with disclosed local exposure (VST, NRG for ERCOT; TLN, CEG for PJM) vs out-of-region regulated utilities (XLU ex those names), entry after the forecast, 1-5 session option payoffs.

## Tried / why blocked
- EIA-930 (API, DEMO_KEY works) holds one day-ahead demand forecast per balancing authority per hour, not the archive of earlier vintages, so a revision series cannot be built; only forecast vs climatology, which is a weather signal, not this idea.
- ERCOT and PJM publish the multi-day forecasts but keep only a short rolling window on their public sites; archives need their data portals (ERCOT MIS archive with registration, PJM Data Miner 2 with an API key).
- Generator exposure: VST/NRG/CEG/TLN disclose regional capacity in 10-K text only; VST listed 2016, TLN relisted 2023: small samples.

## Unblocks it
- PJM Data Miner 2 key (load_frcstd_7_day with evaluated_at history) and/or ERCOT MIS archive access; then summer-peak revisions 2018+, IS 2018-2022, OOS 2023+.
- Or start a forward daily snapshot of ERCOT/PJM 7-day forecasts now (forward-only OOS).
