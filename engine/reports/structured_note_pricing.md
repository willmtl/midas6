# Structured-note payoff vs listed options and bills (List 12, idea 83)

## Idea
Replicate a structured note's payout (including early redemption paths) with listed options and T-bills, value the issuer credit exposure separately, and compare with the note's actual offer price.

## Status: blocked
- Needs note terms at scale: underlier, barriers, coupons, call schedule, offer price and estimated value. These live in SEC 424B2 pricing supplements (free-text HTML/PDF, thousands per month) or vendor sets (SRP, Bloomberg). Nothing on disk; no 424B2 parser exists in the repo.
- Same blocker as the autocall item in List 11 (`spx_autocall.md`).
- Issuer credit leg needs issuer CDS or senior bond spreads (not on disk).

## What would unblock it
- A 424B2 parser for one issuer family with a fixed template (for example a single bank's autocallables on SPX/NDX), or an SRP export.
- Then: price each note on its trade date from `chain_eod` (SPY/QQQ, long-dated strikes from `leaps/`) and FRED bills; the gap between replication value and offer price is the fee. Most issuers already print an "estimated value" (typically 2-5% below offer) in the supplement, which is a free first check.

## Partial result
None. Note: a retail trading edge is unlikely; the result would size the fee embedded in notes, not a trade.
