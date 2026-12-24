# Overnight index put after a futures loss trigger (List 10 #8) — BLOCKED

## Idea
Compare three ways of buying index puts:
- before the close;
- in the overnight session (SPX/XSP GTH, Cboe 20:15-09:15 ET) after futures cross a loss threshold;
- at the US open.

Use the same premium budget for all three, and count losses before the first executable overnight quote.

## Why blocked
- No overnight option quote history. ThetaData Standard (this key; see memory `thetadata-tier`) serves RTH option quotes only; SPX GTH quotes are not in the history endpoints the repo uses. Cboe DataShop sells GTH SPX quotes; that is the unblock.
- No intraday futures history in the repo (ES/NQ minute bars). EODHD 1m covers stocks/ETFs only in RTH and has no futures (memory `eodhd-coverage`).
- Partial that is possible later: the trigger frequency and "loss before the open" could be measured from ES 1m (e.g. Databento/FirstRate), but option P&L at the overnight quote cannot.

## What unblocks it
- Cboe DataShop SPX/XSP GTH option quotes (paid) + ES 1m bars.
- Without those, a cheap proxy: buy the puts at the US open after a large ES overnight drop, measured from the QQQ/SPY open vs prior close, and compare with buying at the prior 15:50. Not done here: it reduces to the existing gap studies and does not test the overnight session.
