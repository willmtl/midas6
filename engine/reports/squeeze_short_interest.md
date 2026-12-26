# Short squeeze setups with FINRA short interest + IBorrowDesk

Script `engine/experiments/squeeze_short_interest.py`; output `squeeze_short_interest.txt`. 2017..2026, 11,417 tickers; costs 2 bp a side (+10 bp if $ volume < $20M); placebo = 300 random same-date name medians.

## Results (20-session median per trade)
- high short interest -0.38, short % >= 20 -1.39, days to cover >= 8 -0.31; all placebo p 1.00.
- borrow squeeze -0.18, fee spike -0.76, availability collapse -0.15.
- combined short interest + borrow + price -2.19 (n 757, IS -2.19, OOS -2.31); short % >= 20 + fee spike + price -8.59 (n 118). Every year negative 2018-2026.
- Reverse (covering finished after a rally): rally + short interest down >= 40% -11.34 (n 271); rally + fee collapse -4.52. Fades, as expected, but fading = shorting.

## Verdict
Buying squeeze setups loses at every hold, IS and OOS (matches squeeze_classic / squeeze_borrow / squeeze_cover). The mean is lifted by rare winners (VERI +158%, LGND +91%), the median is negative. Only use: avoid list for long picks. Dead as a buy signal.
