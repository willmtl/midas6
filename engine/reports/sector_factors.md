# What drives each sector: multi-factor regression (2026-12-26)

`engine/experiments/sector_factors.py`. Weekly SPDR sector returns 2014-01..2026-12 (XLC from 2018-06, XLRE from 2015-10),
regressed jointly on style factors (ETF spreads: market SPY, size IWM-SPY, value IWD-IWF, momentum MTUM-SPY, quality QUAL-SPY,
low vol USMV-SPY) and macro factors (weekly change in 10y yield, 2s10s curve, Baa-10y credit spread, 10y breakeven; log return of
WTI oil and the broad dollar). Explanatory, not a trade signal. ICE high-yield spread dropped: FRED only serves its last 3 years
(it silently cut the first run to 2024+).

## Results
Market explains 47-80% of every sector's weekly variance. The table is what moves each sector **against the market**
(sector minus SPY regressed on the non-market factors). Share = part of variance explained; sign = direction.

| sector | R2 | R2 vs market | top drivers vs market | top driver 2014-19 / 2020-26 / last 3y |
|---|---|---|---|---|
| XLK Technology | 93 | 66 | value 50% (-), low vol 12% (-), momentum 4% (+) | value / value / value |
| XLF Financials | 88 | 60 | value 52% (+), 10y yield 4% (+), size 3% (+) | low vol / value / credit spread |
| XLE Energy | 74 | 62 | value 36% (+), oil 26% (+), breakeven 2% (+) | oil / value / oil |
| XLU Utilities | 67 | 60 | low vol 46% (+), 10y yield 7% (-), value 7% (+) | low vol / low vol / value |
| XLP Cons Staples | 70 | 62 | low vol 38% (+), value 12% (+), size 4% (-) | size / value / value |
| XLRE Real Estate | 73 | 48 | low vol 30% (+), 10y yield 10% (-), size 3% (+) | low vol / size / 10y yield |
| XLI Industrials | 88 | 43 | value 36% (+), size 5% (+), credit spread 2% (-) | low vol / size / momentum |
| XLB Materials | 80 | 42 | value 31% (+), size 6% (+), dollar 5% (-) | low vol / dollar / dollar |
| XLV Health Care | 68 | 39 | low vol 30% (+), quality 3% (+), value 2% (+) | momentum / quality / quality |
| XLY Cons Discretionary | 84 | 24 | value 10% (-), size 8% (+), oil 3% (-) | value / value / low vol |
| XLC Communication | 75 | 15 | value 5% (-), momentum 5% (-), breakeven 2% (-) | - / value / value |

Joint-regression effects worth knowing (sector % per 1-sd week of the factor, all |t| > 2.6):
- Energy: oil +1.49%, value +2.0%, breakeven +0.27%. Oil is the only macro factor that matters this much anywhere.
- Rates: 10y yield up hurts Utilities and Real Estate (-0.5% each), Discretionary and Staples (-0.16 to -0.18%); helps Financials (+0.28%).
- Dollar up hurts Materials (-0.34%) and Real Estate (-0.22%).
- Curve 2s10s and credit spread add nothing once market and value are in.

## Takeaways
- Three things beyond the market move sectors: **value vs growth** (Tech, Financials, Energy, Industrials, Materials,
  Discretionary), **low vol / defensiveness** (Utilities, Staples, Real Estate, Health Care), and **oil** (Energy). Rates are a
  minor fourth (Utilities, Real Estate, Financials). The others are noise.
- The top driver is not stable for every sector: Industrials, Materials, Health Care and Financials change their leading driver
  across periods. Tech, Utilities and Energy are stable.
- Not done: the predictive test (does a factor's last month forecast next month's sector return). Value/growth and low vol are
  themselves hard to forecast; the earlier valuation rotation (`sector_value_rotation.md`) already found no edge.
