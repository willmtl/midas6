# List 12 #62: airline traffic vs ticket yields — REFUTED

Script `engine/experiments/list12/industry.py` (#62 block), raw output `list12_industry.txt`.

## Setup
- Traffic: BTS air revenue passenger miles (FRED AIRRPMTSID11, SA). Fares: CPI airline fares (CUSR0000SETG01, SA) as the yield proxy (no public yield-per-mile series with release dates).
- 3-month log change of each, z vs the trailing 36 months; quadrants at |z| > 0.5. Data months 2005+, 2020-2021 excluded.
- Entry: first session of month m+4 (RPM for month m lands ~3.5 months later; current FRED vintages, revisions ignored).
- Outcome: equal-weight DAL UAL LUV ALK AAL open-to-close over 21 / 63 sessions minus SPY (share proxy; options only if a signal survived). IS data < 2018, OOS 2018+ ex-COVID. One row per month.

## Result (basket minus SPY, median / win)
| rule | IS 63d | OOS 63d |
|---|---|---|
| all months | +1.5% / 54% (n 152) | -2.2% / 41% (n 80) |
| traffic up, fares down | -3.6% / 40% (n 15) | never fires |
| traffic down, fares up | +9.2% / 61% (n 18) | -11.7% / 33% (n 6) |
| fares up only | +6.9% / 63% (n 51) | -7.8% / 38% (n 24) |
| traffic up only (control) | -0.7% / 46% (n 41) | -1.1% / 38% (n 8) |
| traffic down only (control) | +4.2% / 55% (n 40) | -5.0% / 38% (n 29) |

The pricing-strength quadrant looked good IS and reversed OOS; ex-top-10% means are negative in every OOS cell. The passenger-count signal alone has no edge either. Options not priced.

## Limits
Monthly sample is small (6-26 OOS rows per quadrant); CPI fares are a list-price index, not airline yield (revenue per passenger mile). Quarterly reported yields would mean an earnings-text parser.
