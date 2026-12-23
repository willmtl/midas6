# List 11 #3: auto lenders on used-car prices and delinquencies, vs XLF

Script: `engine/experiments/used_car_lenders.py`; output `used_car_lenders.txt`.

## Test
- Manheim index history is not on disk; Cox publishes only recent values freely. Proxy: CPI used cars and trucks (FRED CUSR0000SETA02), 3-month change.
- A month's value is used from the 20th of the following month.
- "Big decline" = the 3-month change in the bottom fifth of all earlier months (past only, CPI history since 1953).
- Delinquency filter: FRED DRCLACBS (consumer-loan delinquency, quarterly), rising, used with a 5-month lag from quarter start.
- Trade: short an equal-weight basket of ALLY, CACC and COF against long XLF for 21 sessions. Bars start 2019.
- FRED timed out from the container, so the series were curl'd and imported into the cache.

## Result (short-vs-XLF, % points)
| signal | period | n | sum | median | win | sum without top 10% |
|---|---|---|---|---|---|---|
| big decline | IS 2020-23 | 17 | -19.7 | -0.88 | 47% | -5.4 |
| big decline | OOS 2024+ | 10 | +15.2 | +2.18 | 70% | +25.8 |
| big decline + delinquency up | IS 2020-23 | 15 | -23.8 | -0.88 | 47% | -9.5 |
| big decline + delinquency up | OOS 2024+ | 7 | +17.3 | +0.45 | 71% | +8.6 |
| other months (control) | IS 2020-23 | 31 | -20.9 | -0.64 | 42% | -10.3 |
| other months (control) | OOS 2024+ | 24 | +4.8 | +0.98 | 54% | +24.3 |

- Rank correlation of the used-car change with the forward lenders-minus-XLF return: IS +0.02, OOS +0.17.

## Verdict
**Refuted.** The short loses IS. Its OOS gain matches the control months, so it reflects lenders lagging XLF through 2024-25 in general, not the used-car signal. Adding the delinquency filter changes nothing.

## Would unblock a sharper test
- Manheim mid-month flash values (Cox Automotive, paid history).
- Lender-level ABS 60+ day delinquency from the monthly Fitch/KBRA subprime auto indices or the issuers' 10-D filings.
