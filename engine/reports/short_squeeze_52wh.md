# Short squeeze at new 52-week highs (video 9LdnwbS5ALA)

Claim: small caps with high short interest that hit a new 52-week high, after a month without one, run further: ~1.36 sd
in 21 days vs ~1 sd for other bins. The video itself concludes this is no edge.

Test: `engine/experiments/short_squeeze_52wh.py`, the whole US market from Polygon's grouped days, 2018-01 to 2026-11.
- Filters: close >= $3, volume >= 100k.
- Short interest: FINRA days to cover (DTC), each settlement used 8 sessions later. There is no float data, so DTC stands in for SI % of float.
- The cached DTC floors at 1, so the "0-1" bin is empty.
- Measure: excess return over 21 sessions vs the equal-weight market.
- Events: 16,954 new highs, compared against all stock-days in the same DTC bin.

| 21-session excess | new high: mean / median / P>+20% / mean without top 1% | all days: mean / median |
|---|---|---|
| DTC 1-2 | +0.53 / -0.09 / 4.3% / -0.13 | +0.06 / -0.31 |
| DTC 2-4 | -0.15 / -0.21 / 2.8% / -0.65 | +0.07 / -0.33 |
| DTC 4-7 | -0.17 / -0.16 / 3.7% / -0.67 | +0.05 / -0.39 |
| DTC 7+ | +0.19 / -0.23 / 5.6% / -0.45 | -0.10 / -0.68 |

- Highest DTC: 2018-21 is +0.47 mean, but -0.16 without the top 1% (the 2021 meme squeezes). 2022+ is -0.17 mean, -0.64 median.
- High-DTC names do have fatter right tails (P>+20% of 5.6-6.6% vs 2.8-4.3%), but that holds on every day, not just at new highs. It costs a lower median.
- Without the top 1%, every bin is negative.

Verdict: confirmed, there is no edge. A new 52-week high adds nothing to short interest; the squeeze payoff is a lottery tail
carried by 2021. No trade. This matches dtc_cross: high DTC is not a long signal.
