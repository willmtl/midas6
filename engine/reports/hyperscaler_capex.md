# List 12 #67: hyperscaler capex mapped to suppliers — REFUTED (equal-weight); exposure weighting BLOCKED

Script `engine/experiments/list12/industry.py` (#67 block), raw output `list12_industry.txt`.

## Setup
- Capex of MSFT GOOGL AMZN META from SEC companyfacts XBRL (operating cash flow minus free cash flow, de-cumulated, `fetch_financial_history._extract_reports`), point in time by filing date.
- Event: day after the last of the four filed for a calendar quarter (41 quarters 2016-2026). Signal: change in aggregate capex YoY growth (acceleration up / down) and YoY > 25%.
- Outcome: equal-weight NVDA AVGO ANET AMD MU MRVL minus SMH over 21 / 63 sessions (share proxy). IS events < 2022, OOS 2022+. Sector-move control: SMH minus SPY after the same events.

## Result (suppliers minus SMH, median / win)
| rule | IS 21d | IS 63d | OOS 21d | OOS 63d |
|---|---|---|---|---|
| acceleration up | +3.3% / 75% (n 12) | +4.2% / 75% | +1.3% / 67% (n 12) | -3.8% / 45% |
| acceleration down | +0.4% / 67% (n 9) | +1.2% / 56% | +2.3% / 75% (n 8) | +8.1% / 88% |
| YoY > 25% | +0.9% / 71% (n 14) | +1.3% / 71% | +1.8% / 77% (n 13) | +2.6% / 58% |

The IS edge of acceleration reverses OOS at 63d; OOS the deceleration quarters did better (2022-23 AI rally tail, ex-top-10% mean +12.8% still from few rows). Supplier outperformance after every capex print is the 2023-26 AI trend, not the capex signal. SMH minus SPY 63d: acceleration up median +3.7% (n 23), down +3.0% (n 17): the sector move does not separate either. Options not priced.

## Blocked part
Weighting suppliers by disclosed customer exposure needs 10-K customer-concentration text (unnamed "Customer A" in most filings, named hyperscalers rarely) or a supply-chain dataset (Bloomberg SPLC, FactSet Revere). Not available.

## Caveat
XBRL capex for 2018 shows +94% / +120% YoY (AMZN tagging / lease treatment); a cleaner series would use each company's reported "purchases of property and equipment" plus finance leases consistently.
