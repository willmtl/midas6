# Stock-offering (at-the-market) short: paper trade started (2026-12-25)

Lead: Sharpe-3 round 44 (`sharpe3_round44_short_sleeves.md`): adding the at-the-market offering short (fee >= 10%, SPY-hedged,
21 sessions) lifts the mix OOS 2.88 to 3.12, but only 2.73 without the 10 best days and 2.85 without the best 5% of trades.
Rerun on the corrected reference (2026-12-25, `core_candle_calendar_bug.md`: 3.17 / 2.82 / 2.41): raw short, IS-picked w .7:
IS 3.37 / OOS 3.06 / no-10-best 2.67; SPY-hedged w .5: 3.25 / 3.04 / 2.65; +75 bp a side 2.92 / 2.51; one session later 2.97 / 2.56;
without the best 5% of trades 2.81 / 2.40 (= reference, so the gain is all tail); 2024 1.28 vs reference 1.32.
The backtest assumes borrow is located at the IBorrowDesk fee and fills at the open; the paper trade measures that forward.

## Setup (`engine/experiments/atm_paper.py`, Celery `atm-paper-daily`, 23:30 UTC weekdays)
- Each weekday: 8-K full-text search "at-the-market offering" filed in the last 4 days (live month uncached), ticker from the
  filer name, same filter as the backtest: last close >= $3, 20-day median dollar volume $1-10M, no entry for the ticker in 90 days.
- Records today's IBKR fee and shares available (FTP usa.txt) as kind=entry; each pending/open short gets a daily kind=fee mark.
- Ledger `engine/.cache/paper/atm_shorts.jsonl` (append-only); scored table `OUT/auditor/atm_paper.csv`.
- Paper short opens at the first open after it was recorded, only with IBKR shares and fee >= 10%; held 21 sessions against
  long SPY, fee = mean of its daily marks, 25 bp a side; delisted = covered at the last close.

## First run
Test run with a 30-day window found 4 offerings passing the filter: 2 with fee < 10% (skipped), 1 at fee 248% with 10,000
shares (QSPC, pending). Test ledger deleted; live window is 4 days so entries match the backtest's first-open-after-filing timing.

## Verdict
Open. Judge after >= 30 closed shorts: median and ex-top-5% net, share located, fee drift vs entry, compared with the backtest
rows in `short_leads_real_borrow_rows.csv` (lead atm, fee0 >= 10).
