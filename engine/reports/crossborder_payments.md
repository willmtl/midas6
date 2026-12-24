# List 12 #70: cross-border vs domestic payment volume — BLOCKED

No script run (no data).

## What the test needs
Published cross-border and domestic payment volume growth for V and MA (and PYPL, AXP where disclosed), dated, monthly or quarterly 2012+; signal = cross-border acceleration relative to domestic; payment-network spreads vs shares and vs the total-volume figure, controlling for the dollar (DXY / FRED DTWEXBGS).

## Tried / why blocked
- Visa's operating metrics (monthly U.S. payments volume, processed transactions, cross-border growth) are released as 8-K exhibits / on its IR site, Mastercard's only quarterly with earnings. Not an XBRL tag; not in EODHD/SEC companyfacts.
- Quarterly figures come out with earnings, so a quarterly test is the earnings signal itself; the useful part is Visa's intra-quarter monthly updates, which need a text parser over Visa 8-K/IR releases.
- No repo dataset holds these volumes.

## Unblocks it
- A parser for Visa's operating-metrics releases (EDGAR 8-K exhibits, ~2015+, ~100 dated releases) with cross-border growth ex-intra-Europe; or a vendor KPI set (Visible Alpha, Daloopa).
- Then: event = release date, MA/V spreads 5-21 sessions, IS 2015-2021, OOS 2022+ ex-2020.
