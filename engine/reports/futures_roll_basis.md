# Futures-roll basis dislocation and next-session index option repricing (List 12, idea 26)

*Blocked: no equity-index futures history on any current feed.*

## Idea
On quarterly ES/NQ roll days, test whether a calendar-spread (basis) dislocation, after rates and dividends, predicts
next-session repricing in index options.

## What was checked
- Polygon/Massive (stocks/options plan), EODHD and ThetaData (options Standard) keys: no CME futures quotes.
- An option-implied forward (put-call parity on SPX/QQQ) can be built from cached chains, but the signal is the gap
  between the futures calendar spread and fair carry; without the futures leg there is nothing to compare.
- At most ~40 roll events since 2016 (4 a year), so even with data the test would be small.

## What would unblock it
Daily (better: 15:50) ES and NQ front/next contract prices on roll weeks (Databento `GLBX.MDP3`, CME DataMine, or
Barchart), SOFR for financing, and index dividend estimates (or the option-implied dividend from cached chains).
Then: roll-spread residual vs fair carry on roll days, and next-session change in 7-30 DTE ATM IV and the
put-call-parity forward.

## Partial result
None.
