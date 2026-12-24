# Stock-signal techniques on small caps (2026-12-24)

Script: `engine/experiments/smallcap_signals.py` (`drop100` argument = variant). Raw output: `smallcap_signals.txt`
(strict mask), `smallcap_signals_drop100.txt` (every >100% day removed).

**Task:** rerun the live stock signals (RSI(2) dip-buy, 3 down days hold 5, 5-bar z-score mean reversion, deep pullback)
with the original rules on small caps: IWM, XBI, and single-name baskets from the flagship point-in-time panel
(cap < $2B, delisted names kept, price >= $3, 20-day median dollar volume >= $1M), split biotech/pharma vs non-biotech.
786 names, 109 live per day (29 biotech). 2016 to 2026-12. IS before 2021, OOS 2021+.

**Costs:** single names 25 bp a side = 50 bp round trip (stress test 50 bp a side = 100 bp round trip); ETFs 2 bp a side.
Stack comparison: stack excess-of-bills Sharpe 2.19 (IS 2.42, OOS 1.91) + k x stream.

## Bad-print mask
734 daily returns > 100%. Fake (masked, with the next/previous day): 371, of which 178 give back over half the log move
the next day, 148 undo the day before, 211 trade < 1,000 shares (overlapping). Kept as real: 363.
Split check: 0 of 734 fall within 3 days of a split, but that count is **not evidence**: of the 232 tickers with a
>100% day, only 105 have any split rows in Polygon `/v3/reference/splits` (fetched live; same ticker and date format; reverse splits
included). The remaining 127 have none. Nearest split from any >100% day: min 5 days, median 718 days (AWEB 5d,
INPX 5d, BIOR 7d, BLUE 9d, SONN 13d, all reverse splits). Prices are already split-adjusted (`adj_close`), so a properly
adjusted reverse split shows no jump. A missing adjustment is caught by the reversal and volume tests, not the split test.

## Results (Sharpe all / IS / OOS, net)
| technique | universe | strict mask | drop every >100% day | stack add |
|---|---|---|---|---|
| RSI(2) dip-buy | all small | -0.22 | -0.36 | none |
| | biotech small | 0.03 | -0.20 | none |
| | non-bio small | -0.12 | -0.18 | none |
| | XBI 2bp | | 0.64 (0.62/0.86) | +0.5x: 2.29/2.48/2.06 (78 trades) |
| 3 down days hold 5 | all small | 0.20 | -0.25 | none |
| | biotech small | 0.09 | -0.06 | none |
| | non-bio small | 0.29 (OOS 0.11) | -0.08 | none |
| | IWM 2bp | | 0.71 (0.61/1.45) | +1x: 2.35/2.48/2.21 (81 trades, w/o best 10 days 0.36) |
| 5-bar z-score < -1 | all/bio/non-bio | -0.48/-0.50/-0.18 | -0.89/-0.73/-0.68 | none |
| deep pullback | all small | 0.26 | 0.16 (-0.08/0.26) | none |
| | biotech small | 0.54 (0.63/0.32), w/o best 10 days -0.01 | 0.37 (0.22/0.32) | +0.25x 2.19 = none |
| | non-bio small | 0.17 | lower | none |
| | IWM 2bp | | | +1x: 2.29/2.56/1.99 (49 trades) |
| | XBI 2bp | | | +0.5x: 2.26 |

At 50 bp a side almost every single-name basket goes negative. The right tail carries what is left: the drop100 variant
loses 0.1-0.45 Sharpe per cell. ETF numbers do not depend on the mask.

## Verdict
- Single-name small-cap baskets: **refuted** for all four techniques. None beats costs reliably, none raises the stack.
  Biotech deep pullback is the best (0.54), but it is zero without its best 10 days and adds nothing to the stack.
- IWM/XBI at ETF costs: small adds (+0.10 to +0.16 stack Sharpe) on 49-81 trades in 10 years. Too few trades to separate
  from noise, and IWM 3 down days overlaps the live QQQ 3 down days. **Not adopted**; a candidate for paper trading only.
