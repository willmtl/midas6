# List 12 #43: foreign investors' currency-hedged Treasury yield → IEF

Script: `engine/experiments/rates_credit_l12.py hedged_ust`; output `hedged_ust.txt`.

## Test
- No daily FX-forward history on disk, so a monthly covered-interest-parity proxy: hedged UST 10y for a JPY (EUR) investor = UST 10y (Treasury par curve) − (US 3m − JP (EZ) 3m interbank, FRED IR3TIB01*), minus the investor's domestic 10y (IRLTLT01JPM156N / IRLTLT01DEM156N).
- Signal: monthly change of that spread, residual after an expanding past-only OLS on the UST 10y change; top / bottom fifth of the past 60 months.
- Outcome: IEF next-month return. IS before 2018, OOS 2018+.

## Result (IEF next month, %)
| group | half | n | median | win | sum without top 10% |
|---|---|---|---|---|---|
| JPY hedged yield up | IS | 11 | −0.02 | 45% | −1.3 |
| JPY hedged yield up | OOS | 31 | +0.26 | 55% | −8.2 |
| JPY hedged yield down | IS | 22 | +0.05 | 50% | −5.1 |
| JPY hedged yield down | OOS | 20 | −0.98 | 40% | −21.6 |
| EUR hedged yield up | IS | 14 | −0.49 | 29% | −5.5 |
| EUR hedged yield up | OOS | 24 | +0.17 | 54% | −2.9 |
| EUR hedged yield down | IS | 22 | −0.01 | 45% | −9.1 |
| EUR hedged yield down | OOS | 23 | +0.65 | 65% | −4.9 |
| all months | IS / OOS | 131 / 107 | −0.06 / −0.08 | 48% / 48% | |

## Verdict
**Refuted (proxy).** Every group flips sign between halves (JPY "down" +0.05 IS / −0.98 OOS; EUR "up" −0.49 IS / +0.17 OOS) and the samples are small. No stable link from hedged-yield attractiveness to IEF.

## Would unblock
Daily USDJPY / EURUSD 3m forward points (or cross-currency basis) to rebuild the hedged yield daily and at weekly horizons.
