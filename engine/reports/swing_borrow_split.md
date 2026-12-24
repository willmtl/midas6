# Borrow data split of 4%-day recoveries (List 10 #7) — REFUTED (2026-12-24; was blocked)

## What was tried
- Searched the repo for borrow data.
  - `engine/experiments/auditor_scan.py:347` `ibkr_borrow()` reads IBKR's short-stock FTP file (`ftp2.interactivebrokers.com/usa.txt`). That file is the current snapshot only: today's fee and available shares, with no history.
  - Cached elsewhere: FINRA bi-monthly short interest (`finra_si`) and Reg SHO daily short volume (`regsho`). Neither one is a borrow fee or a share availability.

## Why blocked
- The test needs the fee and the availability on the days before each swing signal (2020-2026). IBKR does not publish historical borrow files.
- Paid sources do have it: S3, Ortex, IHS Markit / S&P Securities Finance, iBorrowDesk. iBorrowDesk is a free scrape of IBKR, but only for roughly the last several months per ticker, and only on request.
- **2026-12-24 correction: unblocked.** iBorrowDesk keeps daily IBKR fee, rebate and availability since 2015-07-13 (the line above was wrong). Full US export is on disk: `engine.data.borrow()`, see DATA.md.

## What unblocks it
1. Start logging the IBKR `usa.txt` snapshot daily now; `ibkr_borrow()` already parses it. After about 12-18 months there are enough swing trades (~40/yr) to split.
2. Or buy history from Ortex or S3.

## Partial proxy (not run)
- Splitting swing trades by the FINRA short-interest change before the signal is possible with cached data.
- But SI is bi-monthly with a 2-week lag, and it measures something different from fee and availability, so it would not answer the question.
- Option-premium check: once a split exists, compare call-spread prices across the subsets using `swing_target_upside.py`-style 15:50 quotes.

## Result (2026-12-24): refuted, no split to use
Script: `engine/experiments/swing_borrow_split_run.py`; output `swing_borrow_split.txt`, rows `swing_borrow_split_rows.csv`.
Trades: `swing_entry.csv` 4% day rules, pullback10 (live sleeve, 180) and k0 (every signal, 315). Borrow: `engine.data.borrow()`,
rows dated before the entry day (fee0 = last row in the 7 days before; fee5 = last row ~5 sessions earlier). Call spread
(pullback10, cached EOD chains): long call nearest the close at the ask / short +10% at the bid, 25-45 days, closed on the exit day.
- Coverage: an IB row before entry for 174/180 pullback10 and 303/315 k0 trades.
- The swing names are large caps at general-collateral borrow: fee0 median 0.25%, p90 0.41%, max 1.5%. Fee up >= 1.5x: 4
  pullback10 / 2 k0 trades; availability halved: 2 / 3. Too few to test; none in OOS.
- The only split with numbers is fee 0.3-1% vs GC, and it flips sign between halves (shares, median / win / worst):

| pullback10 | IS | OOS |
|---|---|---|
| all | n 130, +13.7 / 79% / -36 | n 44, +14.5 / 82% / -12 |
| fee <= 0.3% (GC) | n 113, +14.2 / 81% / -36 | n 26, +13.8 / 88% / -5 |
| fee 0.3-1% | n 15, +4.7 / 67% / -14 | n 18, +17.5 / 72% / -12 |

- k0 the same: GC IS +9.2 / OOS +4.1, fee 0.3-1% IS +3.3 / OOS +4.1.
- Call spreads by fee bucket: fee 0.3-1% IS median -78% of debit (n 7) vs OOS +126% (n 9); GC +1% IS vs +99% OOS. Every
  bucket has p5 -100%. The spread result tracks the period, not the borrow.
- Verdict: borrow fee and availability carry no signal on these names (they are almost never hard to borrow). Keep shares, no
  borrow filter. The borrow data matters for small-cap shorts, not for this sleeve.
