# Equity options after a downgrade to junk (fallen angels) — blocked

**Idea:** Trade equity options when an issuer is cut from BBB- to BB+ (forced selling by IG bond funds, equity spillover).

**Blocked:** There is no point-in-time credit-ratings history on disk or in our feeds. Polygon, EODHD and ThetaData have no ratings data. The SEC NRSRO page `sec.gov/files/rules/other/2024/nrsro-17g7.htm` returned 404. EDGAR 8-K text search is not usable: issuers rarely 8-K a downgrade, and press coverage is not point-in-time.

**Would unblock:**
- The Rule 17g-7(b) XBRL rating-history files that S&P, Moody's and Fitch must publish (issuer-level, with action dates; free on each agency's regulatory-disclosure page).
- Or a paid ratings feed.
- A proxy without them is LQD/HYG holdings migration from daily ETF holdings files (bond moves from IG to HY index at month-end), which needs CUSIP-to-ticker mapping.

**Partial result:** none. No proxy was faked.
