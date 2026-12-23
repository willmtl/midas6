# Rail traffic divergence: railroad options (List 6 #7): BLOCKED

## Idea
When weekly intermodal traffic and carloads diverge, trade railroad options ranked by each railroad's freight mix. Compare with a stock pair on the same release dates.

## What was tried (2026-12-23)
- AAR weekly rail traffic: `aar.org/data-center/rail-traffic-data/` now redirects to a JS-driven "resource-finder" page with no downloadable file links (checked by curl: no xlsx/csv/pdf hrefs). The history is weekly PDF press releases. Per-railroad weekly carloads/intermodal (UNP, CSX, NSC, CNI, CP) are on each railroad's IR site as weekly reports, mostly recent-only.
- FRED has only **monthly** BTS rail series (carloads, intermodal), which miss the weekly release timing the idea needs.
- Freight mix per railroad (needed for the ranking) is in 10-K segment tables, which are static and obtainable. The binding constraint is the weekly series.
- Partial result: none. A monthly-FRED version would not test the weekly release effect.

## What would unblock it
- AAR weekly traffic history as a file. AAR sells "Weekly Railroad Traffic" data, or it can be scraped from the archive of weekly PDF releases (Wednesday or Thursday mornings, before the open). Needs US total intermodal units and carloads by week since 2019, plus per-railroad lines.
- Then: divergence = z(intermodal yoy) - z(carload yoy) at release. Long the intermodal-heavy railroad and short the carload/coal-heavy one (e.g. CSX vs UNP mix) from the release-day open to t+5. Test IS 2020-23 / OOS 2024+. Price option spreads only if the share pair holds.
