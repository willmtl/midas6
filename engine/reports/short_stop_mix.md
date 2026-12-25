# Squeeze stop on the short sleeves; stock-offering + reverse-split shorts: lead, OOS 3.21 but tail-driven (2026-12-25)

Every short sleeve tested (logs 210-214) dies on its worst trades: dropping the 10 worst events lifts each one well above the reference.
Ex-ante fix: cover at the close of the first day the trade's cumulative P&L on entry notional is <= -10 / -20 / -30%, 25 bp extra on that
day (`backend/short_stop.py` rewrites the saved per-event daily paths; mix by `sharpe3_round44b.py`). Close-based, so gap squeezes are
charged in full at the close. Reference (corrected): IS 3.17 / OOS 2.82 / no-10-best 2.41. Full output `short_stop_mix.txt`.

| sleeve (raw short) | stop | sleeve IS / OOS | IS-picked mix IS / OOS / no-10-best | without best 5% of trades |
|---|---|---|---|---|
| stock offering (at the market) | none | 0.61 / 0.67 | 3.37 / 3.06 / 2.67 | 2.81 / 2.40 |
| stock offering | 10% | 0.85 / 0.68 | 3.42 / 3.03 / 2.63 | 2.78 / 2.36 |
| stock offering | 20% | 0.91 / 0.66 | 3.49 / 3.04 / 2.64 | 2.72 / 2.30 |
| stock offering | 30% | 0.79 / 0.50 | 3.44 / 2.96 / 2.56 | |
| reverse split | none | 0.07 / -0.02 | 3.18 / 2.78 / 2.37 | |
| reverse split | 10% | 0.87 / 1.04 | 3.37 / 3.04 / 2.66 | 2.79 / 2.38 |
| reverse split | 20% | 0.79 / 0.39 | 3.34 / 2.69 / 2.28 | |
| reverse split | 30% | 0.55 / 0.29 | 3.27 / 2.73 / 2.33 | |
| Reg SHO joiner | 20% | 0.60 / -0.20 | 3.25 / 2.59 / 2.16 | |
| high borrow fee | 20% | below zero | below reference | |
| **stock offering + reverse split 10%** | none / 10% | 0.80 / 1.01 | **3.45 / 3.21 / 2.84** | 2.73 / 2.32 |
| stock offering 20% + reverse split 10% | | 1.09 / 1.04 | 3.58 / 3.22 / 2.84 | 2.61 / 2.19 |

Combined sleeve (stock offering + reverse split with 10% stop, raw, IS-picked w .8): +25 bp a side 3.13 / 2.75; +75 bp 3.00 / 2.60;
enter one session later 3.10 / 2.72; drop 10 best events 3.10 / 2.71; drop best 5% of events 2.73 / 2.32 (below reference).

Caveats: the stop does nothing for the stock-offering short (its losses are gradual); for reverse splits only the 10% level works and the
ordering is not monotone (10% 3.04, 20% 2.69, 30% 2.73), so 10% is picked out of three after seeing OOS. Reverse-split entry is > 10 days
after execution (panel limit). The gain is still carried by the best 5% of trades.

Verdict: lead, best OOS so far (3.21) and it survives costs, a one-session delay and dropping the 10 best events, but not the best 5% of
trades, and OOS without the 10 best days is 2.84. Not Sharpe 3 robustly. Next: add reverse splits (>= $3, $1M+ dollar volume, shortable,
10% close stop) to the stock-offering paper trade to measure real locates, fees and stop fills.

Paper trade started 2026-12-25: reverse-split leg in `engine/experiments/atm_paper.py` (src=rsplit), same ledger and Celery task as the stock-offering short.

## Stop-level plateau check (2026-12-25)
Stops 5 / 7.5 / 10 / 12.5 / 15% (`STOPS=.05,.075,.1,.125,.15 short_stop.py`, sets now named in per mille, e.g. rsplitstop100):

| stop | reverse split alone in mix: OOS / no-10-best | without best 5% of trades | stock offering + reverse split: OOS / no-10-best | without best 5% |
|---|---|---|---|---|
| 5% | 2.78 / 2.40 | 2.48 | | |
| 7.5% | 2.93 / 2.56 | 2.66 | 3.19 / 2.81 | |
| 10% | 3.04 / 2.66 | 2.79 | 3.21 / 2.84 | 2.73 |
| 12.5% | 2.96 / 2.58 | 2.76 | 3.19 / 2.81 | 2.70 |
| 15% | 2.90 / 2.51 | 2.79 | 3.15 / 2.76 | 2.68 |
| 20% | 2.69 / 2.28 | | | |

The combined mix is flat at OOS 3.15-3.21 for stops 7.5-15%, so the 10% choice is not a lucky spike; the 20% drop for the reverse split
alone is the outlier. Tail dependence is unchanged: without the best 5% of trades every version is at or below the reference (2.82).
