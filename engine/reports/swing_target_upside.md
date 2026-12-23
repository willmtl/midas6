# Keep upside after the +20% swing target: buy calls with 10% of the gain (2026-12-23)

Script `engine/experiments/swing_wheel/swing_target_upside.py`, full output `swing_target_upside.txt`, rows `swing_target_upside_rows.csv`.
4% day pullback10 trades 2020-03+, the 71 that exit at the +20% target. At 15:50 on the exit day, spend 10% of the realized gain
(avg 2.04 pt of position) on an ATM call or an ATM/+10% or ATM/+20% call spread, first expiration >= exit + 30 (or 60) days.
Long leg bought at the ask, short leg sold at the bid; closed at 15:50 on the last session <= expiration (long at the bid, short at the ask).
Compared with the current exit (0), the same dollars in stock (stk_b) and the spread's entry net delta held as shares (stk_d).

## 30 DTE (n 66-67; IS 2020-23 n 48-49, OOS 2024+ n 18), sum in pt of position
| structure | opt sum | IS | OOS | median | win | ex-top5% | opt - delta shares |
|---|---|---|---|---|---|---|---|
| long ATM call | -53.4 | -44.9 | -8.6 | -1.40 | 25% | -63.5 | -56.2 |
| ATM/+10% | -46.8 | -37.6 | -9.2 | -1.22 | 30% | -56.3 | -50.8 |
| ATM/+20% | -52.5 | -44.1 | -8.5 | -1.23 | 26% | -63.9 | -54.4 |

- Delta-matched shares: +2.7..+4.0 pt in total (IS -3.6..-5.4, OOS +7.6..+8.1); same dollars in stock: about 0.
- After a target exit, the stock's median 30-day return is +2.4% but its mean is -1.0%. There is no continuation the options could capture,
  and 30-day calls on these names cost 5-7% of spot. The calls lose about 60-75% of the budget per trade (median), in both halves.
- 60 DTE: only 7 trades have quotes (most names list no 60d expiry or the chain fetch failed: 58 missing legs). All lose (-5.6 pt). Too small to use.

Verdict: refuted. Keep the current exit. Buying limited upside after the target loses the premium in both halves and against delta-matched shares.
