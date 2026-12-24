# Blocked: List 12 #76, #78, #79, #80 (international, 2026-12-24)

Tried from the backend container (internet, EODHD, ThetaData keys). None got a usable history; no partial run.

## #76 Indian regional monsoon revisions → industries, INDA options beyond shares
- Tried: IMD publishes regional forecast updates only as PDF press releases; there is no machine-readable revision history.
  No mapping of Indian industries to regional rainfall exposure. INDA chains are not in `chain_eod`.
- Events: ~2 forecast updates per year (late May, early August), so ~14 events 2019-2026 even with data.
- Unblock: a hand-built table of IMD forecast revisions from the press-release PDFs plus a sector weight map (rural consumption,
  fertiliser, tractors). Even then, 14 events cannot separate an effect from noise.

## #78 South African power availability, EZA or miner spreads vs commodities and rand
- Tried: eskom-calendar `manually_specified.yaml` (GitHub beyarkay) only carries 2025-05 entries; Eskom's data portal Energy
  Availability Factor (EAF) download needs a browser session. EskomSePush history is behind a paid API.
- Unblock: daily EAF or load-shedding stage history 2019+ (Eskom data portal CSV, saved by hand). Then test EZA − (gold, PGM, rand)
  residual after stage increases.

## #79 Australian iron-ore shipments vs Chinese demand, EWA spreads vs shares
- Tried: Port Hedland Pilbara Ports monthly throughput is published as PDFs/HTML tables; no history API. EODHD has China NBS/Caixin
  PMI and exports, but those cover only the demand half.
- Unblock: monthly Port Hedland iron-ore exports history (Pilbara Ports Authority), saved by hand. ~90 monthly points 2019+.

## #80 WCS–WTI discount, Canadian heavy producers (CNQ, CVE, SU, IMO) vs crude-only rule and XOM/COP
- Tried: Alberta economic dashboard API (`api.economicdata.alberta.ca`) answers 403; the dashboard page 525; EODHD has no WCS symbol;
  open.alberta.ca search returns no WCS series. Daily WCS settlements are on paid feeds (CME WCS futures, Argus).
- Unblock: monthly WCS history from the Alberta dashboard CSV download (browser), or the CER / EIA monthly heavy-crude prices. Then
  test CNQ+CVE+SU − XOM+COP returns over 21 sessions after the differential's monthly change, IS 2019-23 / OOS 2024+.
