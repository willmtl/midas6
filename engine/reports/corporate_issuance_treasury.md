# List 12 #50: Treasury follow-through after heavy corporate bond issuance days — BLOCKED

No script run.

## What the test needs
Daily investment-grade USD corporate issuance (dollar amount priced per day, with pricing date), 2010+. Signal: unusually large issuance days (e.g. top tenth vs the trailing year, or > $30bn). Outcome: Treasury yields / IEF and TLT over the next 1-5 sessions versus matched days; price Treasury options only if a move remains after the issuance day.

## Why blocked
- Daily corporate issuance by pricing date is vendor data (Bloomberg, Informa/IFR, Dealogic). SIFMA publishes monthly totals only, which cannot isolate issuance days.
- EDGAR 424B2 filings give a partial daily list, but large IG issuers' debt (and 144A deals, a big part of the market) is not consistently filed by pricing date. A parser was not attempted: coverage would be unknown, so a null result could not be trusted.

## Partial result
None.

## Would unblock
A daily IG issuance calendar (Bloomberg NI/ IFR history or a vendor feed). With it, the test is quick: Treasury par curve (home.treasury.gov) and IEF/TLT bars are already reachable.
