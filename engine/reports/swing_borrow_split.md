# Borrow data split of 4%-day recoveries (List 10 #7) — BLOCKED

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
