# SLV after CME silver margin hikes (List 6 #4) — BLOCKED (partial result)

Script: `engine/experiments/slv_margin_hike.py`, output `engine/reports/slv_margin_hike.txt`.

## Why blocked
The idea needs every silver margin change with its announcement and effective timestamps. CME's clearing advisories
(cmegroup.com/clearing/notices, /notices/clearing, historical-margins) return HTTP 403 to scripts (Akamai), and no other
free source lists them. A web search (2026-12-23) gave exact announcement dates for only 8 hikes: 2021-02-01, 2025-12-11,
2025-12-26, 2025-12-30, 2026-01-29, 2026-02-02, 2026-02-05 and 2026-11-24. It gave no exact dates for 2020, 2022-2024 or
the Sep-Nov 2025 series ("more than half a dozen" hikes). That leaves 1 IS event (2020-23) and 7 OOS events, clustered in a
single silver blow-off. Times of day are also unknown, so whether a hike was public before the close is uncertain.

## Partial result (8 events, not a verdict)
SLV return from the announcement-day close, compared with control days that have the same 5-day-return tercile and 20-day vol within ±25%:
- All 5 hikes that followed a rally (5-day return +10..+21%) were followed by a negative next day, ranked at the 0-8th
  percentile of the controls: -8.3% (2021-02-01), -2.6%, -7.2%, -6.6%, and -28.5% (2026-01-29, the Jan-30 crash).
- After the 3 hikes that came after a selloff (2026-02-02, 02-05, 11-24), the next day was flat to up.
- The 5- and 10-day returns do not hold the effect: the 10-day median excess is +9%, with 3 of 8 negative. One event (2026-01-29) is
  most of the downside.
- Reading: "hike into a rally, then a one-day reversal" fits 5 of 5. But n = 5, 4 of them in one 2025-26 episode, the timing is
  unverified, and the result is dominated by one crash. That is not enough to pass IS 2020-23 and OOS 2024+ separately, so options were not priced.

## What would unblock it
CME clearing advisory archive (#YY-NNN advisories with timestamps), from a browser session or a paid data vendor, or a
hand-built list from CME's PDF advisories for 2011-2026. With roughly 30 or more dated hikes (the 2011 and 2020-21 series included), rerun
this script with the matched control and the announced vs effective split.
