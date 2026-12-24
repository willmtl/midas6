# List 12 #64: trucking shipments vs revenue per shipment — REFUTED

Script `engine/experiments/list12/industry.py` (#64 block), raw output `list12_industry.txt`.

## Setup
- Cass Freight Index shipments (FRED FRGSHPUSM649NCIS) and expenditures (FRGEXPUSM649NCIS), NSA, 2016+ on FRED. Implied revenue per shipment = expenditures / shipments. YoY log change of shipments and of revenue per shipment; quadrants by sign.
- Entry: first session on/after the 20th of month m+1 (Cass prints ~mid-month).
- Outcome: equal-weight ODFL SAIA JBHT KNX XPO CHRW ARCB WERN minus XLI over 21 / 63 sessions (share proxy). IS data < 2022, OOS 2022+. Own-return control: carriers' trailing 21d return minus XLI.

## Result (carriers minus XLI, 63d median)
| rule | IS | OOS |
|---|---|---|
| all months | +3.0% / 59% (n 59) | +0.1% (n 57) |
| shipments up, rate down | never (n 0) | n 1 |
| shipments down, rate up | +3.3% (n 19) | +0.4% (n 25) |
| both up | see raw | -5.0% (n 8) |
| both down | see raw | +1.3% (n 23) |
| shipments up only (control) | +3.3% / 59% (n 37) | -4.0% (n 9) |
| shipments down only (control) | +1.4% / 59% (n 22) | +1.2% (n 48) |

Rank correlation of the divergence (rate growth minus shipment growth) with 63d forward excess: +0.04; own trailing return: -0.06. The divergence the idea wants (volume up, price down) almost never happens on Cass YoY data (the two move together through the freight cycle); the other quadrants show no stable sign. Options not priced.

## Limits
Cass covers shippers' freight bills (mix of modes), not each carrier; 2016+ only on FRED; current vintages.
