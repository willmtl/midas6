# S&P 500 adds/drops in option prices (index rebalance volatility): refuted (2026-12-23)

Script: `engine/experiments/index_add_opt.py`. Output: `index_add_opt.txt`, rows `index_add_opt_rows.csv`.

## Setup
- Events: `index_add.changes()`, Wikipedia effective dates, 2020-03 on. There are 220 events (109 added, 111 removed). 156 have quotes, and 89 are liquid (straddle spread ≤ 20% of mid).
- Entry: 4 sessions before the effective date, at the 15:50 NBBO (ThetaData 5m).
- Straddle: ATM, first expiration on or after the session before the effective date. Bought at the ask, sold at the bid at 15:50 on the effective date. The short is the reverse.
- Control: the same ticker 21 sessions earlier, with the same hold length and the same DTE rule.

## Results (straddle P&L, % of debit)
| group | n | long median | short median | mid median | IS / OOS long median |
|---|---|---|---|---|---|
| added, event | 17 | -10.1 | -25.5 | +1.6 | -15.1 (n10) / +12.5 (n7) |
| added, control | 43 | -18.4 | -1.1 | -9.1 | -23.1 / -17.8 |
| removed, event | 7 | -18.6 | -3.0 | -6.5 | -16.2 / -23.1 |
| removed, control | 22 | -39.3 | +13.1 | -24.4 | -39.5 / -39.3 |

- **Adds:**
  - IV is 2.5 pts above the control (paired, n 10). The realized move is larger: median 5.2% vs 2.0% for the control.
  - The long straddle beats the control (paired median +22%), but still loses at ask/bid overall: median -10%, 47% win.
  - Its sign flips between IS and OOS, on n 10 / n 7.
  - Shorting the add is clearly bad: 6% win, worst -194%.
- **Removes:** no edge either way at ask/bid, n 7.
- **Front term structure:** where an expiration falls before the rebalance (n 6), the market prices almost no extra event move (median 0.00%). Every realized move was larger than implied, but n is tiny.

## Verdict
Refuted as a trade. Adds do move more than plain days, and the options partly price that in. After the spread, the long straddle loses in-sample and only wins OOS, on 7 events. Do not short options into adds. Retest only with a larger liquid sample (Russell or Nasdaq-100 changes).

## Caveats
- Effective dates come from Wikipedia, and the announcement is assumed to be about 5 sessions before the effective date. Announcement-day entry was not tested.
- Only 89 of the 220 events are liquid.
