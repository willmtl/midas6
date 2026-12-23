# Hedge the biggest single-company exposure: name put spread vs the same premium on QQQ (batch 4, idea 1)

Scripts: `engine/experiments/swing_wheel/swing_name_hedge_underlying.py` (underlying check), `engine/experiments/swing_wheel/swing_name_hedge.py` (`fetch` mode pulls ThetaData serially). Output: `engine/reports/swing_name_hedge.txt`, `engine/reports/swing_name_hedge_rows.csv`.

## Which exposure dominates
In the stack, the largest single company is the open 4% day pullback10 slot: 6% of equity. QQQ's top holding seen through the wheel's QQQ notional is at most ~9% x QQQ exposure, and less once cash, puts and hedges are counted. Of the 160 swing names since 2020-03, only GOOG/GOOGL, META, TSLA and a few others are also QQQ top holdings, and they add at most ~1-4% of look-through. So the test hedges the slot name.

Underlying check: the slot's losses are idiosyncratic.
- 31 IS trades had an open gap of -5% or worse during the hold. QQQ was flat (hold return > -2%) on 29 of them.
- The worst 10% of trades had a QQQ hold return of -1.9% mean IS and +1.0% OOS.
- Correlation between trade return and QQQ over the hold is 0.47.

## Test (real quotes)
- At 15:50 on d_in, buy a 95/85 put spread on the name (one spread per 100 shares held; long at the ask, short at the bid), expiring on the first Friday at least 30 days out. Sell it at 15:50 on d_out (long at the bid, short at the ask). Held past expiry, it is valued on the last session.
- Alternative: the same premium dollars in a QQQ 95/85 put spread on the first Friday at least 30 days out.
- 150 of 160 trades were priced. 10 had no chain, e.g. XYZ.

| subset (n) | name spread sum, pt of position | QQQ spread sum |
|---|---|---|
| all (150; IS 107 / OOS 43) | -421 (IS -324, OOS -97), win 6% | -402 (IS -303, OOS -99), win 5% |
| name gap <= -5% (34) | -115, win 6% | -112, win 6% |
| QQQ hold <= -5%, broad selloff (8) | +9.8 | +18.2 |
| worst 10% of trades (15) | +18.1 (IS +13.7, OOS +4.4), win 60% | -10.6, win 33% |

- Premium averages 3.4% of the position (median 2.9%), held about 21 sessions.
- Per-trade return distribution:

| | mean | 5th pct | 10th pct | worst |
|---|---|---|---|---|
| unhedged | +11.85% | -7.0% | -3.0% | -28.1% |
| name hedge | +9.05% | -6.8% | -5.3% | -23.1% |
| QQQ hedge | +9.17% | -8.0% | -4.9% | -23.2% |

- Name-gap trades: the name hedge loses about as much as the QQQ hedge. Gaps happen after entry, mostly down from a higher price, and the trade still averages +12%. The puts are often not in the money at exit.

## Verdict
REFUTED for both hedges.
- The name put spread is the right instrument for the slot's actual tail: it is positive on the worst 10% of trades, IS and OOS, while the QQQ hedge loses there. The QQQ hedge only pays in the 8 broad selloffs, which the stack's own QQQ hedge already covers.
- Neither pays its premium. The name hedge costs 2.8 pt of position per trade, about a quarter of the sleeve's +11.85% mean. Its 5th percentile is unchanged (-7.0 to -6.8) and its 10th percentile gets worse (-3.0 to -5.3).
- At the stack level: 6% slot x -2.8 pt x ~22 trades/yr is about -0.4% of equity per year, to cut a worst case of about -1.7% of equity (28% x 6%) to -1.4%.
- Keep the 6% slot size as the single-name risk control.
