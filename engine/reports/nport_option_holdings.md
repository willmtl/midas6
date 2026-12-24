# Fund option positions from N-PORT filings (List 12, idea 84)

## Idea
Use the public filing date of funds' N-PORT reports to see changes in their listed-option holdings; test whether the change predicts underlying returns beyond contemporaneous open interest and price action.

## Status: blocked
- N-PORT option positions sit in the derivative section (`derivativeInfo` / `optionSwaptionWarrantDeriv`) of each fund's monthly XML. The repo only has equity rosters (`.data/nport_rosters.json`, used for index-driver work), no derivative records.
- Building it means bulk-downloading the quarterly N-PORT data sets from SEC (`Form N-PORT Data Sets`, ~GB per quarter), parsing the derivatives table, mapping option contracts to underliers, and dating each by its public release (filings become public 60 days after quarter end, only the third month of each quarter). The 60-day lag makes the positions stale by construction.
- Open interest history is on disk only for the tickers in `open_interest/`.

## What would unblock it
- SEC N-PORT financial-statement data sets (quarterly ZIPs from sec.gov/dera/data), parsed to (fund, underlier, put/call, strike, expiry, contracts, filing date).
- Then: per underlier, net fund put/call change on the release date vs forward 5/20d return, controlling for the OI change over the same quarter.

## Partial result
None. Prior: positions are 60-150 days old at release, so any signal must survive that lag; low prior.
