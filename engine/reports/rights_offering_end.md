# End of a rights offering (List 12 #33)

Script: `engine/experiments/list12/company_events.py rights_end`. Output: `l12_company_events.txt`.

## Setup
- Events: EDGAR full-text 8-K: "rights offering" + "expired" + "subscription price", "expiration of the rights offering",
  2016-10..2026-12, one per ticker per 180 days, close >= $3, 20d median dollar volume >= $5M.
- Entry next session's open; forward 5/21/63 sessions minus SPY; matched-move controls as in `convert_call_redemption.md`.

## Results
- Only 10 events pass the liquidity screen (IS 8, OOS 2); rights offerings are mostly small caps and closed-end funds.
- IS medians: 5d -2.2% (win 38%), 21d -7.2% (25%), 63d -11.0% (12%); vs matched -2.0% / -5.4% / -6.0%.
- OOS (n 2): -57% and -76% at 63d (two distressed issuers).

## Verdict: blocked (too few liquid events); what there is points down, not up
- A call spread or share purchase after the subscription period loses in 7 of 8 IS cases at 63d.
- The "stabilizes above the subscription price" filter was not applied: it needs the subscription price parsed from each
  8-K. With n 10 it would not change the verdict.
- Unblock: include closed-end funds and sub-$5M names with a share-only test (options don't exist there), or parse
  subscription price and final share count from 424B3/8-K text.
