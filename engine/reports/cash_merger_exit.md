# Cash merger closes: sell adjusted options or hold for settlement (List 12 idea 30)

Script: `engine/experiments/cash_merger_exit.py`; raw output: `cash_merger_exit.txt` (ThetaData, one 15:50 bulk quote per
name per session, 18 calls).

**Question.** When an all-cash takeover closes, listed options are adjusted to deliver the cash price, and OCC
accelerates their expiration: an ITM call then pays exactly deal − strike shortly after the close. Is the last executable
exit (selling at the bid on the final sessions) worse than holding for settlement, and by how much?

**Method.**
- Six all-cash deals:
  - ATVI $95, last session 2023-10-12
  - HZNP $116.50, 2023-10-05
  - SGEN $229, 2023-12-13
  - SPLK $157, 2024-03-15
  - CTLT $63.50, 2024-12-17
  - JNPR $40, 2025-07-01
- Window: the last 3 sessions of each deal.
- Contracts: calls with strike between 50% and 95% of the deal price and a bid.
- Gap = (intrinsic − bid) / intrinsic, where intrinsic = deal − strike. Also measured against the mid.

**Results.** Median gap on the last session (and the two sessions before):

| deal | last session: intrinsic − bid | per contract | earlier sessions |
|---|---|---|---|
| ATVI | 10.8% | $210 | 7.0%, 6.0% |
| HZNP | 9.5% | $200 | 10.6%, 8.9% |
| SGEN | 3.9% | $240 | 14.3%, 4.1% |
| SPLK | 2.9% | $175 | 3.1%, 3.4% |
| CTLT | 9.6% | $200 | 12.9%, 11.9% |
| JNPR | 14.1% | $210 | 37.3%, 6.7% |

- The bid sits below intrinsic on every deal and every session (minimum per-session median 2.9%).
- The mid sits about 1% above intrinsic, so the discount is all spread: call bid-ask runs about $300-440 per contract.
- Capital tie-up from holding: the cash arrives on the accelerated settlement, a few business days after the close. On a
  $20-200 intrinsic that costs well under 0.1% at 5% rates, far less than the bid discount.

**Verdict.** Hold ITM options through a cash merger close for settlement, or work a limit near the mid; never hit the
bid.
- Small sample (6 deals), but the sign is the same in every one.
- Not relevant to the QQQ wheel. It is a rule for any single-name position caught in a cash takeover.
