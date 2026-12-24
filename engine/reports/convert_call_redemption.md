# Convertible called for redemption (List 12 #31)

Script: `engine/experiments/list12/company_events.py convert_call`. Output: `l12_company_events.txt`.

## Setup
- Events: EDGAR full-text 8-K search (8-K body or EX-99 press release), 2016-10..2026-12: "convertible senior notes" + "notice of redemption",
  "convertible (senior) notes" + "called for redemption", "redemption of" + "convertible senior notes" + "conversion rate".
  One event per ticker per 180 days. Close >= $3, 20d median dollar volume >= $5M (names that can carry listed options).
  612 events (381 tickers): IS 354 (< 2024), OOS 258.
- Entry: open of the session after the filing session. Forward 5/21/63 sessions minus SPY.
- Control for the rally that usually comes first: each event is compared with the median of the same ticker's other sessions
  (away from any call) whose day move is within 2pp and whose prior-21-session return is within 10pp of the event's.

## Results (medians; ex-top10% means in the txt)
| | IS raw | IS vs matched | OOS raw | OOS vs matched |
|---|---|---|---|---|
| prior 21d run-up | +2.0% median (56% up) | | | |
| 5d | -0.50% (47%) | -0.21% (48%) | +0.24% (51%) | +0.39% (56%) |
| 21d | +0.13% (50%) | +0.54% (53%) | -0.17% (49%) | +0.56% (52%) |
| 63d | -3.69% (45%) | -2.65% (47%) | -3.23% (42%) | -2.67% (44%) |

## Verdict: refuted as an upside (call) trade; small 63d lag, too small for puts
- No follow-through after the call: 5d/21d excess is within +-0.6% in both halves.
- The one consistent pattern is a 63d lag of ~-2.7% vs matched days in IS and OOS (win 47% / 44%); ex-top10% means ~-5%.
  A 63-session put spread on that drift would not cover its premium (a -2.7% median move over three months is inside
  any ATM put's cost). Not adopted.
- Skew part not tested: the stock shows no follow-through to price, and the 210-name `chain_eod` store covers only a
  minority of these issuers (mostly small/mid caps).

## What would extend it
- Split forced conversions (stock above the conversion price, shares delivered) from cash redemptions; the 8-K text says
  which. Dilution from share settlement is the likely cause of the 63d lag.
