# GLD vs IAU for the same gold call spread (List 6 #10): REFUTED (always GLD)

Script: `engine/experiments/gld_iau_spread_choice.py`. ThetaData 15:50 chains were fetched for the first Wednesday of each month from 2020, 0 skips. Output in `gld_iau_spread_choice.txt`, rows in `gld_iau_spread_choice_rows.csv`.

## Test
- **Structure:** a ~30-day call spread, long the strike nearest spot and short the strike nearest +5%, on each fund's own strike grid.
- **Execution cost:** round-trip half-spreads plus $0.65/contract/leg, as a % of net-delta gold notional.
- **Rounding:** the error from whole contracts against a $10k or $50k delta-notional target.
- **Sample:** 46 months have quotes for both funds. GLD has 46 usable months and IAU 81. GLD's ≥25-day expiry chain was missing or too thin in the other months; those months are dropped, not filled in.

## Result
| | always GLD | always IAU | cheaper each month |
|---|---|---|---|
| cost median (IS / OOS) | 0.22% (0.21 / 0.22) | 2.57% (2.57 / 1.48) | 0.22% |
| cost p90 | 0.35% | 7.6% | 0.35% |

- IAU was cheaper in 0 of 46 months. IAU options are thin, with wide quotes relative to premium, and the $1 strikes on a ~$40-60 fund push the short leg to +4.5% instead of +5%.
- **Whole-contract rounding favours IAU:** at a $10k delta target the rounding error is a median of 15% (p90 32%) for GLD against 2% for IAU. At $50k it is 3% against 0.3%. That matters only for very small positions, and a cost gap of about 2.3% of notional on every trade swamps it.

## Verdict
REFUTED: choosing per trade never picks IAU. Always trade GLD options. Use IAU shares only for small top-ups where whole-contract rounding matters.
