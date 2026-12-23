# HYG NAV discount with bond-trade confirmation (List 6 #3): BLOCKED

## Idea
Trade HYG discounts to NAV only when trades in its underlying bonds confirm them, then use call spreads.

## What was tried (2026-12-23)
- Bond-trade confirmation needs FINRA TRACE trade prints for HYG's ~1,200 holdings. Historical TRACE needs a FINRA data-vendor licence or WRDS. The free FINRA site shows only recent per-bond trades, one bond at a time, with no bulk history. **Blocked.**
- NAV history (needed even without TRACE):
  - The iShares fund-data download (`.../1467271812596.ajax?fileType=xls&dataType=fund`) returns the HTML page to a script, even with a browser UA and referer. It needs a browser session.
  - EODHD has no NAV ticker for HYG (`XHYGX`, `HYG.IV`, `HYG-IV`, `HYGIV`, `IHYGX`, `HYG.NV` all 404). Its fundamentals carry no premium/discount field. EODHD's `X<tk>X` NAV tickers cover closed-end funds only (used in `swing_wheel/cef_discount.py`).
  - Nothing is in engine/.cache.
- Partial result: none. Without a NAV series the discount itself cannot be measured.

## Caveat for whoever unblocks it
HYG's NAV uses evaluated **bid-side** bond prices, so HYG structurally trades at a premium. In stress (March 2020), HYG traded at a 5%+ discount because the stale evaluated NAV lagged real bond prices. Bond trades confirm a discount only when trades print below the evaluated marks. That is the point of the TRACE filter, and why the discount alone is not a signal.

## What would unblock it
1. NAV history: save the iShares "Premium/Discount" history by hand from a browser (Fund Data xls, "Historical" sheet, daily NAV since 2007), or get it from Bloomberg/Morningstar.
2. Bond confirmation: TRACE Enhanced historical (FINRA licence, about $ per year) or WRDS academic TRACE. A weaker free alternative is the daily ICE BofA HY index level from FRED (`BAMLHYH0A0HYM2TRIV`). It is itself an evaluated index, not trades, so it does not replace TRACE.
3. Then: discount z-score on day t, confirmed only when the TRACE volume-weighted price change of the holdings is at most the NAV change. Test the HYG share return t+1..t+5 IS 2020-23 / OOS 2024+, and price call spreads only if the effect holds.
