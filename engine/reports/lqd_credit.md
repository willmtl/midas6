# List 12 #49: LQD call spread + Treasury put spread when credit starts tightening

Script: `engine/experiments/rates_credit_l12.py lqd_credit`; output `lqd_credit.txt`.

## Test
- Credit spread = FRED BAA10Y (fetched outside the stack, passed in). Signal: 10-session change ≤ −10bp while the previous 10-session change was ≥ 0 (tightening starts). Non-overlapping ≥ 10 sessions, 85 events.
- Outcome over 21 sessions: LQD alone vs LQD − rolling beta × IEF (the paired call spread + Treasury put spread stripped of duration). IS 2004-2016, OOS 2017+.

## Result (21d, %)
| group | half | n | median | win | sum without top 10% | all-sessions median |
|---|---|---|---|---|---|---|
| LQD alone | IS | 40 | +0.03 | | | |
| LQD alone | OOS | 42 | +0.20 | 55% | −20.9 | +0.06 |
| LQD rates-hedged | IS | 40 | +0.26 | 57% | +5.4 | +0.01 |
| LQD rates-hedged | OOS | 42 | +0.27 | 64% | +1.6 | +0.10 |

## Verdict
**Weak lead, not adopted.** Hedging out duration helps in both halves (median +0.26 / +0.27 vs LQD alone +0.03 / +0.20; win 57% / 64%; still positive without the top 10%). But the edge over all sessions is only ~+0.2 pt per month of notional; two option spreads (four legs on LQD and IEF) cost more than that in bid-ask. Options not priced.

## Would unblock
LQD / IEF chain history to price the four legs; worth it only if a larger effect shows up.
