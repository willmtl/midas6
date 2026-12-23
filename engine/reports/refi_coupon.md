# Expensive refinancing put spreads (List 6 #5): BLOCKED

## Idea
Compare the new debt coupon with the coupon on the debt it replaces. Buy put spreads when the extra interest is large relative to cash flow, with cheaper refinancers as controls. Related backlog item (things_to_try line 158) is blocked for the same reason: no debt-maturity schedule.

## What was tried (2026-12-23)
- Data on disk and keys: EODHD fundamentals (balance-sheet total debt, interest expense, cash flow, quarterly), Polygon, ThetaData options, FRED, and SEC EDGAR (free).
- None gives **issue-level** debt: coupon, maturity, and which notes the proceeds redeem.
  - EODHD fundamentals have only aggregate debt and interest expense.
  - A proxy (interest expense / average debt jumping) is exactly the fake proxy the rules forbid: it mixes floating-rate debt, hedges and timing.
- Partial result: none.

## What would unblock it
- FINRA TRACE / FISD (Mergent) bond master: issue date, coupon, maturity and CUSIP per issuer, which identifies new notes and the notes they replace. Licensed (WRDS).
- Free path, with heavy work: parse SEC EDGAR 8-K Item 2.03 and 424B2/424B5 prospectus supplements for coupons and "use of proceeds ... to redeem our X% notes due Y". About 2-5k events since 2020, but the parsing is unstructured text and it needs a validation sample.
- Then: extra interest = (new coupon - old coupon) × amount / trailing FCF. Event study on the share return after the pricing date (8-K time), IS 2020-23 / OOS 2024+, top decile vs bottom decile as controls. Price put spreads only if the share effect holds.
