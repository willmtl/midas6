# List 12 #44: issuer short bonds vs long bonds before a refinancing → equity put spreads — BLOCKED

No script run (no event set).

## What the test needs
Daily (or at least weekly) prices or spreads for the same issuer's short-maturity and long-maturity bonds, plus the refinancing events (new issue or tender dates). Signal: short-maturity spread widens sharply versus the issuer's longer bonds (an inverted issuer credit curve) before a known refinancing; trade equity put spreads; compare with the issuer's equity skew alone.

## Why blocked
- Issuer bond prices: FINRA TRACE per-CUSIP history needs a TRACE licence or a vendor (the FINRA site gives only recent single-bond lookups). Not on disk (DATA.md); not in EODHD or Polygon.
- Single-name CDS curves (1y vs 5y) would also work, but CDS data (Markit / ICE) is not available.
- The repo's `hyg_nav_discount` and `pff_upside` tests hit the same wall (index proxies only).

## Partial result
None. An index proxy (e.g. BAA10Y vs a short-dated credit ETF) would measure market-wide curve shape, not the issuer's own refinancing stress, so it does not test the idea.

## Would unblock
TRACE enhanced history (FINRA academic/vendor licence) or Markit single-name CDS curves; refinancing dates from SEC 8-K/424B filings (EDGAR, free) can then be matched.
