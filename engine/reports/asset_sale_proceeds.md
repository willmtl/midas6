# Asset sale closed: debt repayment vs other uses of proceeds (List 12 #38)

Script: `engine/experiments/list12/company_events.py asset_sale`. Output: `l12_company_events.txt`.

## Setup
- Events: EDGAR full-text 8-K (body or EX-99), 2016-10..2026-12.
  Debt repayment: "completed the sale" + "proceeds" + "repay", "completion of the sale" + "proceeds" + "reduce debt",
  "completed the divestiture" + "repay"; minus filings that also mention buybacks.
  Other use: "completed the sale"/"completed the divestiture" + "share repurchase"; minus the debt set.
  One per ticker per 180 days; close >= $3, 20d median dollar volume >= $5M.
- Debt set 324 events (IS 229, OOS 95); buyback/other set 293 (IS 206, OOS 87).
- Matched-move controls (same ticker, day move within 2pp, prior 21d within 10pp). Entry next open; forward minus SPY.

## Results (medians vs matched, win rate)
| | debt IS | debt OOS | buyback/other IS | buyback/other OOS |
|---|---|---|---|---|
| 5d | -0.18% (47%) | -0.95% (40%) | | |
| 21d | -1.56% (41%) | -2.91% (42%) | -0.37% (47%) | -0.62% (48%) |
| 63d | +0.60% (51%) | -4.27% (38%) | +1.34% (54%) | -3.53% (40%) |

## Verdict: refuted (for upside debit spreads); leverage-change filter blocked
- Paying down debt with sale proceeds is not followed by a rerating: the debt set lags matched days by 1.6% / 2.9% over 21d
  (IS / OOS) and does no better than sales whose proceeds go to buybacks.
- *Blocked part:* "materially changes leverage" needs net debt / EBITDA before and after each sale (point-in-time
  balance sheets: the backend DB's financial reports or XBRL company facts per issuer). Not built; the text split above
  stands in.
