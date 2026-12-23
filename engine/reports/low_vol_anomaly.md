# Low-volatility anomaly (video 3OZULDiezUA, QuoteLinks)

Claim (US stocks >= $100M, 2014-2026, monthly sort by 3-year vol): calmest fifth 9.8%/yr, wildest 3.7% (DD -55%), middle ~10%;
"lottery" stocks (vol >= 100%) 64% down a year later, median -25%.

Test: whole-market grouped days 2017+, equal weight, monthly rebalance, quintiles by 252- and 756-session daily vol.
Script `engine/experiments/low_vol_anomaly.py`, output `low_vol_anomaly.txt`. No market cap: 63-session median dollar
volume >= $2M stands in. Price only (unadjusted closes, no dividends): calm stocks pay more, so Q1 is understated by
~2-3%/yr. Stocks with a +-60% day voided 252 sessions (split artefacts), which also trims the wildest names.

## Result: risk not rewarded, but calm does not win either

| Quintile (252d vol) | CAGR all | 2018-21 | 2022+ | maxDD | CAGR w/o best 5% months |
|---|---|---|---|---|---|
| Q1 calmest | +2.2% | +4.1% | +0.6% | -21% | -1.2% |
| Q3 | +6.4% | +8.5% | +4.7% | -33% | -0.5% |
| Q4 | +7.3% | +11.2% | +4.3% | -35% | -1.5% |
| Q5 wildest | +3.1% | +10.1% | -2.2% | -52% | -8.6% |

- Q5 is worst after removing its best months (-8.6%): its return is all tail. That part of the claim holds.
- Q1 lags the middle by ~4-5%/yr in both halves; dividends close only about half of that gap. The video's "calm earns
  as much as the middle" does not hold here (different start: 2018+ vs 2014+).
- 756-session vol (2020+): same order (Q1 +2.3%, Q4 +8.7%).
- Lottery (vol >= 100%), 1 year ahead: 54% down, median -8.4% (video: 64%, -25%), but mean +26% and 16.7% double.
  Skewed losers, not a clean short.

## Verdict

Partial. Avoid the wildest quintile (deep DD, tail-only return); no case for tilting to the calmest. Nothing for the
stack, which holds QQQ/mega caps. Not adopted.
