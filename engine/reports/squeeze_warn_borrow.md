# Short-squeeze warning + IBKR borrow inputs (2026-12-24): borrow adds a little ranking power, no trade
Script: `engine/experiments/squeeze_warn_borrow.py`, raw output `squeeze_warn_borrow.txt`. Same population, labels and L2 logistic as
`short_squeeze_warn.md`, plus IBKR borrow from IBorrowDesk (`engine.data.borrow()`): log fee, fee change over 5 / 20 sessions, change in
shares available over 5 sessions, log shares available, missing-fee flag. Only rows dated before the signal day (shift 1 session).
Fit on in-sample (IS) 2020-23, scored on out-of-sample (OOS) 2024+. IB fee known on 90% of name-days (IS 86%, OOS 96%).

## Ranking (precision = share of alarms followed by a squeeze within 10 sessions; false alarms per month)
| model | AUC IS / OOS | top 0.1% OOS prec / false/mo | top 0.5% OOS prec / false/mo / recall | top 2% OOS prec / false/mo |
|---|---|---|---|---|
| base (short interest, FTD, Reg SHO, price) | 0.802 / 0.804 | 8.1% / 4.1 | 7.4% / 11.5 / 11.4% | 5.7% / 27.7 |
| base + borrow | 0.817 / 0.813 | 6.7% / 3.5 | 7.9% / 9.4 / 10.7% | 6.4% / 24.8 |
| borrow + price only | 0.784 / 0.787 | 7.1% / 2.6 | 8.3% / 7.1 / 5.8% | 7.4% / 20.2 |

- AUC +0.01 both periods. Precision at the alarm level moves by under 1 point, in both directions: the top 0.1% got worse, top 0.5-2% a bit better with fewer false alarms. Still 9 of 10 alarms are false.
- The borrow weight that matters is low shares available (coef -0.43), not the fee level (-0.01) or fee rise (-0.04). Median IS fee: 57% (log 0.455) before squeezes vs 33% otherwise.
- Simple rule "high short interest + fee >= 20/50/100% + fee rising over 5 sessions": precision 3-6% IS and 1.6-5.9% OOS. Worse than the model.

## High-fee filter on the call-spread entry (top-0.5% base alarms, 196 with a spread)
| fee the day before | IS squeeze rate / spread win / median / doubled | OOS squeeze rate / spread win / median / doubled |
|---|---|---|
| < 10% | 8.3% / 6% / -69% / 0% (n 32) | 5.9% / 14% / -81% / 0% (n 74) |
| 10-50% | 17.4% / 6% / -81% / 6% (n 16) | 11.1% / 30% / -57% / 10% (n 10) |
| >= 50% | 18.8% / 18% / -70% / 9% (n 11) | 11.1% / 0% / -88% / 0% (n 8) |

A fee of 10% or more doubles the squeeze rate (8% to 17-19% IS, 6% to 11% OOS), but the call spreads still lose in more than 70% of cases. High-fee names have dear calls, so the spread loses anyway. n = 8-16 per cell. **No help to the entry.**

## Does a high fee flag the Reg SHO short losses?
Can't tell. Only 28 of 322 treated events since 2020 have an IB row the day before (most of these names are delisted or renamed, and IB's file
uses the latest symbol). In those 28, a fee >= 50% had 15% of losses <= -50% (n 13), vs 12% for fee < 10% (n 8). Too few rows. Of the worst 8 losses
(EYEN -501%, TJGC -192%, LEDS -189%, ...), 7 have no IB row. A missing IB row is itself the warning: the name may not be borrowable at IB at all.
The parent's `regsho_short_borrow` (symbol join on the entry week) is the better test.

## Verdict
Borrow inputs add about +0.01 AUC and a few points of precision at wide thresholds. The useful signal is falling shares available. The warning stays a
risk flag (cut or skip shorts, size calls small), not a trade. The high-fee call-spread filter is refuted.
