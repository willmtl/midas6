# Max pain as a direction: does price drift toward the max-pain strike by expiry? (2026-12-24)

Script: `engine/experiments/max_pain_drift.py`; output `max_pain_drift.txt`. Earlier pin test: `pinning.py`, RESEARCH_LOG 2026-12-14 batch 2 #2 (expiry close no nearer max pain than the mirror strike; butterflies at the max-OI strike lose at quotes).

## Setup
- All 37 tickers with cached open interest (large caps + SPY QQQ IWM GLD), 2020-2026. Weekly and monthly expirations.
- Entry at every close Monday-Thursday of expiry week. OI = OCC count at that session's open. Strikes within ±10% of spot.
- Max pain = the listed strike that minimises the total payoff to option holders.
- Trade: shares toward max pain, from the entry close to the expiry close, 2 bp round trip, in % of spot. 49,716 entries.
- Control: the long-only return split by the side max pain sits on. Market-neutral version: return minus the mean of all tickers for the same entry and expiry.
- Caveat: Monday to Thursday entries into one expiry overlap, so t-stats are inflated by about 2x.

## Result (mean / t / median / win; IS <= 2023, OOS 2024+)
| set | toward max pain, raw | market-neutral IS | market-neutral OOS |
|---|---|---|---|
| all | -0.079 / -5.4 / -0.115 / 48% | -0.003 / -0.2 | +0.002 / +0.1 |
| single names | -0.084 / -5.2 / -0.117 / 48% | -0.007 / -0.4 | -0.008 / -0.3 |
| index ETFs | -0.040 / -1.4 / -0.107 / 47% | +0.027 / +1.1 | +0.083 / +2.8 |
| index ETFs, gap > 1% | -0.030 / -0.8 / -0.100 / 48% | +0.033 / +1.0 | +0.134 / +3.4 |
| monthly | -0.101 / -3.4 / -0.063 / 48% | -0.033 / -1.1 | -0.040 / -1.0 |
| 1 day to expiry | -0.065 / -3.5 / -0.062 / 48% | -0.006 / -0.3 | -0.036 / -1.4 |
| gap 1.5-3% | -0.142 / -5.4 / -0.166 / 46% | -0.043 / -1.6 | -0.000 / -0.0 |

- The raw trade loses. Max pain sits below spot on 63% of entries: in a rising market, open interest builds at lower strikes. So "toward max pain" is mostly a short, and "away" is mostly a long. Long returns are about the same on both sides (max pain above: +0.113; max pain below: +0.162).
- Market-neutral, the signal is zero: the median is about +0.01, the win rate is 50%, and trimmed means are about 0 for every gap size and for monthly and 1-day entries.
- Tails: no set is carried by a few trades. Medians and trimmed means have the same sign as the means.
- By year (gap > 1%, raw): the sign flips (2021 and 2025 are positive). It is not stable.
- The index ETF row is OOS only (IS t 1.0). It is measured against the average megacap, so it is an index-vs-single-name spread, not a max-pain effect. With overlap, the real t is about 1.7. Not pursued.

## Verdict
No edge. Price does not drift toward max pain and does not pin to it (pinning.py). Max pain carries no directional signal beyond the market's own drift. Closes the max-pain idea: pin, butterfly and direction have all been tested.
