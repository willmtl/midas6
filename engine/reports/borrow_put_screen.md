# List 11 #8: borrow-stripped put screen vs plain IV-minus-RV screen

Script: `engine/experiments/borrow_put_screen.py`; output `borrow_put_screen.txt`, `_rows.csv`.

## Test
9 mega caps with cached 15:50 chains (AAPL AMZN AVGO COST GOOGL META MSFT NVDA TSLA), Fridays, ~30d expiry, 5% OTM put sold at bid, held to expiry. Implied borrow from ATM put-call parity forward. Plain screen = put IV (spot, T-bill) - RV20; stripped = Black-76 IV on the parity forward - RV20. Each Friday top 3 minus bottom 3 by screen.

## Result
2924 rows, 346 Fridays. Implied borrow medians -0.2%..-2% (i.e. general collateral; the negatives are American-exercise/dividend noise).
- |stripped - plain IV| median 0.12 vol pt (p90 0.56); rank corr of the two screens 0.999.
- plain top3-bottom3: sum +38.35pt (IS +98.43, OOS -60.08), median +0.089, win 53%.
- stripped: +37.29 (IS +95.72, OOS -58.44). Rank corr(screen, pnl) IS +0.07, OOS +0.06 for both.

## Verdict
Null for this universe (easy to borrow: stripping changes nothing) and the screen itself flips negative OOS.
**Blocked for the real question**: needs hard-to-borrow names plus a borrow-fee history (IBKR stock-loan feed history, ORTEX, S3, Markit/IHS securities finance; none on disk, all paid) and their option chains (not cached; ThetaData pulls per name). Unblock: buy/collect daily fee history for a HTB list, then rerun with fee-adjusted forwards.
