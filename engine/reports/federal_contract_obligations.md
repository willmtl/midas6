# Federal contract obligations (List 10 #4) — BLOCKED

## Idea
Rank newly obligated federal dollars (USAspending, not announced ceilings) against the contractor's relevant segment revenue. Buy call spreads after the first public disclosure, compared with headline-only awards.

## Why blocked (data assembly, not access)
- USAspending's API is free (`/api/v2/search/spending_by_transaction/`). But the work needed is too large for this batch:
  1. Recipient UEI -> parent -> ticker mapping. Most award recipients are subsidiaries, so this is a hand-built map for about 200 public contractors.
  2. Segment revenue per contractor from 10-K XBRL segment tags, which are inconsistent across companies.
  3. The "first public disclosure" date. The action date is not the publication date: DoD announcements come out daily at 17:00 ET on defense.gov, while USAspending can lag by up to 30-90 days. A defense.gov contract-announcement scrape is needed to time entry.
- Not attempted with a partial: without the disclosure date, any return measured from the action date is look-ahead.

## What unblocks it
- Scrape defense.gov daily contract announcements (2015+). They are public and list the obligated amount at award.
- Map awardee names to tickers for the top ~100 contractors. Use the 10-K total revenue as the denominator first, then segment revenue.
- Test the share move first (day+1..+21 vs a sector ETF), by obligation/revenue bucket. Price call spreads only if IS 2020-23 and OOS 2024+ both hold.
