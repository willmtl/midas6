# Treasury futures CTD switches (list 8 #9): BLOCKED

Idea: when the cheapest-to-deliver bond in a Treasury futures contract (TY / US / UB) is about to switch (yield level
crossing ~6% notional coupon, or a new issue entering the basket), futures duration/convexity jumps; trade it or its options.

## What was tried
- Repo data (DATA.md): no CME futures prices, no futures options, no deliverable-basket or conversion-factor data.
- Treasury FedInvest per-CUSIP prices returned 403 (same block as debt_ceiling_bills.md). Treasury daily par yield /
  bill rate CSVs work, but they are constant-maturity curves, not per-CUSIP prices; CTD needs each deliverable's price.
- ThetaData Standard: US equity/index options only; no futures, no futures options.

## Why blocked
CTD = argmin(bond price - futures x conversion factor) over the basket; needs futures settles + per-CUSIP prices.
ETF proxies (TLT, IEF) don't have a CTD, so there is no share-level version of the effect to test first.

## What unblocks it
1. CME settlement history for TY/US/UB (CME DataMine, paid; or Databento GLBX) and per-CUSIP Treasury prices
   (FedInvest once reachable, or TreasuryDirect auction + secondary data).
2. Conversion factors from CME's published formula (computable from coupon and maturity).
3. Options: CME Treasury futures options (Databento GLBX OPT, paid).

No partial result.
