# Cash-secured put entry for the 4%-day swing (List 6 #1): REFUTED

Script: `engine/experiments/swing_wheel/swing_csp_entry.py` (fetch mode pulled 15:50 ThetaData put chains, 0 skips). Output in `swing_csp_entry.txt`, rows in `swing_csp_entry_rows.csv`.

## Test
The sample is the 252 k0 4%-day signals from 2020-03 on that have a put quote. All arms use the same cash budget and the same bracket exit: +20% target, or the close at session 21.

The arms:
- **shares:** buy at the next open.
- **limit:** a 0.97 x signal-close limit order, live for 10 sessions.
- **pb10:** the live pullback10 trade.
- **csp:** sell at the bid, at 15:50 on the signal day, the put nearest 0.97 x or 1.00 x spot. Expiry is the first one at least 10 sessions out, a median of 16 days. If assigned at expiry, run the bracket from K.

Returns are per $ of budget, summed in percentage points (pt). The shares bracket matches swing_entry.csv r with corr 0.989.

## Result
| arm | sum | IS | OOS | median | win | ex-top-5% | worst |
|---|---|---|---|---|---|---|---|
| shares | +1840 | +1568 | +273 | +7.1 | 73% | +1586 | -21.6 |
| limit 0.97 | +1754 | +1352 | +401 | +4.1 | 57% | +1494 | -32.7 |
| pb10 | +1814 | +1291 | +523 | +0.9 | 51% | +1547 | -28.1 |
| csp 0.97 | +915 | +772 | +144 | +3.0 | 90% | +632 | -30.5 |
| csp 1.00 | +1126 | +882 | +244 | +4.2 | 88% | +870 | -31.1 |

- **Missed rallies:** there were 80 big rallies (shares arm >= +15%). The CSP missed 63 of them at 0.97 and 58 at 1.00. The limit order missed 28 and pb10 missed 38.
  - The 4%-day swing pays through its right tail.
  - The put caps each trade at the premium: a 3.0% median at 0.97 and 4.1% at 1.00.
- **Assigned trades:** the put was assigned 25% of the time at 0.97 and 37% at 1.00.
  - The stock leg after assignment had a median of +3.5% at 0.97 and +2.6% at 1.00.
  - 13 and 18 trades lost <= -10% after assignment; the worst was -56%.
  - So the CSP keeps the left tail and cuts the right tail.
- **Unassigned signals at 0.97:** 189 signals collected +610 pt of premium; the shares arm earned +1753 pt on those same signals.
- **CSP vs shares:**
  - IS: -796 pt at 0.97 and -686 pt at 1.00. The medians were -4.4 and -3.7.
  - OOS: -129 at 0.97 and -29 at 1.00, with medians -2.0 and +0.5.
  - The CSP also trails the limit order in both IS and OOS.

## Verdict
REFUTED. The CSP's high win rate (88-90%) costs about half the swing's P&L because it forfeits the big rallies. ATM at OOS 2024+ is close to flat against shares, but not better. Keep share entry (or pb10).
