# First month of options on newly eligible stocks (List 12, idea 23)

*Blocked: needs a point-in-time list of first option listing dates; too many ThetaData fetches for this pass.*

## Idea
Test whether skew from the first liquid week of a new chain (IPOs, spin-offs, newly eligible stocks) predicts later
risk better than the stock's own volatility; controls = comparable firms with established chains.

## What was checked
- The engine's chain caches (`chain_eod`, `chain_1550`) are built per ticker-year for names already studied, so they
  do not contain the first weeks of new chains except by accident.
- ThetaData's symbol list is current, not point in time; finding the first listing date means fetching each
  candidate root's chain around its IPO date (one call per name-month).
- Two ThetaData sessions were shared between six research forks during this pass, so a ~150-IPO fetch was not run.

## What would unblock it
1. IPO and spin-off list with dates (Polygon `/vX/reference/ipos`, or EODHD calendar).
2. Per name, ThetaData `option_history_eod` for the first 60 sessions after the first expiration appears.
3. Skew = 25-delta put IV minus 25-delta call IV in the first liquid week (both quotes two-sided);
   target = realized 60-session vol and max drawdown; control = sector peers with established chains, matched by month.

## Partial result
None.
