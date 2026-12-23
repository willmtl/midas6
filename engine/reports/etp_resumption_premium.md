# ETP premium after resumed creations (List 10 #3) — BLOCKED

## Idea
When an ETP trades above its indicative value during a creation suspension, buy a put spread once the issuer announces a firm resumption date. Then split the P&L into premium closing vs the index falling.

## Why blocked
- Too few events. Known US cases: TVIX (2012), FXE/FXY-style currency ETNs, BOIL/KOLD and UNG-family suspensions (2020-2022), USO (2020, structure change), GBTC-like trusts (not creation-based in the same way), and leveraged ETNs halted by Credit Suisse (2022 TVIX successor, DGAZ...). That is fewer than 10 usable events in 2020-2026, and several had no listed options.
- No iNAV / NAV history in the repo or in ThetaData Standard, so the premium cannot be measured daily. The issuer NAV files (daily NAV) would have to be scraped per issuer.
- The resumption-announcement timestamps are in issuer press releases, which are not in the Polygon news cache for most of these products.

## What unblocks it
- Build a hand list from issuer 8-Ks/424B3 supplements and press releases: suspension date, resumption-announcement date, resumption date. Add daily NAV from the issuer site.
- With n < 10, any result stays anecdotal. Treat it as a one-off trade checklist, not a backtestable rule.
