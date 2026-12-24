# Pharma puts after confirmed generic launch (List 10 #5) — BLOCKED

## Idea
For a brand with meaningful sales, buy a put spread after a confirmed commercial generic launch. Compare it with patent-expiration dates where generic entry was delayed.

## Why blocked
- No launch-date dataset. The FDA's first-generic approvals list gives approval dates, not launch dates; launches are often delayed by settlements or at-risk decisions. Confirmed launch dates are in the generic maker's press releases ("launches", "commercial launch") and in the brand company's 10-Q.
- Brand sales share needs the drug's revenue per product from 10-K disclosures, built by hand per company.
- Event count: launches of drugs with more than 5% of the brand owner's revenue run at roughly 5-10/yr across large and mid-cap pharma. OOS 2024+ would have about 15 events.
- A partial test was possible from Polygon news titles ("launches generic"), but the matched ticker is usually the generic maker, not the brand owner. Mapping the molecule to its brand owner needs the Orange Book (approved-product list), which is not built.

## What unblocks it
- Orange Book `products.txt` + `patent.txt` (free FDA download): molecule -> brand NDA holder -> patent/exclusivity expiry.
- Launch dates from the news cache (generic-maker titles with "launch"), mapped to the brand owner via the Orange Book.
- Then compare the brand owner's share move over days 0..21 after launch vs after patent expiry, IS/OOS. Options only if that holds.
