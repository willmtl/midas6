# Package vs legged spread quotes (list 8 #8): BLOCKED

Idea: compare the price of a vertical/calendar quoted as one complex order (package) with the legged NBBO
(buy at the ask, sell at the bid), to see how much of the legged cost the book could save by working complex orders.

## What was tried
- ThetaData Standard serves single-leg NBBO quotes and trades only; no complex order book (COB) quotes or complex trades.
- Repo has no fill records with package prices (engine/live/state not touched; live fills are single orders, not COB history).

## Why blocked
The package side of the comparison needs Cboe complex order book data (Cboe DataShop "Complex Order Book" / COB top-of-book,
paid) or the OPRA complex trade condition codes (spread trades are flagged in OPRA trades, but ThetaData Standard does not
expose the condition-coded trade tape for this purpose).

## Partial result / what we already know
- Every repo backtest prices spreads legged at the natural (long at ask, short at bid). That is the conservative bound:
  the package can only be equal or better. The legged half-spread is reported per test (e.g. spx_am_pm.txt `half-spread med`).
- So the idea can only *add* edge vs the current backtests; it can't invalidate them.

## What unblocks it
1. Cboe DataShop COB top-of-book for SPX/SPY/QQQ for a sample month, or OPRA trades with condition codes (ThetaData Pro / Value).
2. Cheaper: paper-trade spreads as complex orders at mid, mid - 25%, natural, and log fills (see the calendar paper-trade TODO).
