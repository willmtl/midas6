# Reverse-split short as a Sharpe-3 mix sleeve, real borrow: refuted (2026-12-25)

Lead: log 2026-12-15 (`reverse_split.py`): strong post-split drift (+20 sessions -11.8% vs IWM, both halves) but "not tradable here"
because of borrow; never tested with real fees. Events: Polygon reverse splits 2019-10..2026-11 (ETFs dropped), 5,993.
`high_fee_short.py` EVENTS=rsplit MINPX=3: short at the first open more than 10 days after execution (the grouped panel drops rows within
10 days of a split, so the first ~7 sessions of drift are skipped), open >= $3, 20-day median dollar volume >= $1M, IBorrowDesk fee
charged daily (names without IBorrowDesk rows dropped), 20 sessions, 25 bp a side. 313 traded (IS 93 / OOS 217). Mix by `SETS=rsplit sharpe3_round44b.py`;
full output `rsplit_short_mix.txt`.

| version | event median / mean | worst 5% / best 5% | sleeve Sharpe IS / OOS | IS-picked mix IS / OOS / no-10-best |
|---|---|---|---|---|
| raw short | +3.4% / +0.1% | -70.7% / +53.7% | 0.07 / -0.02 | w .2: 3.18 / 2.78 / 2.37 |
| SPY-hedged | +4.8% / +1.2% | -72.4% / +52.0% | 0.21 / 0.13 | w .1: 3.17 / 2.82 / 2.41 (= reference) |

Reference (corrected): 3.17 / 2.82 / 2.41. Only dropping the 10 worst events helps (OOS 3.12), i.e. squeezes decide it; dropping the
best 5% makes the sleeve negative (OOS -0.50).

Verdict: refuted. The typical reverse-split name does keep falling after borrow, but the shortable, liquid ones squeeze hard often enough
(worst 5% of trades about -71%) to cancel the median. Not a Sharpe-3 route; the 12-15 finding stays a "never hold long" fact.
