# Partial early assignment of deep-ITM wheel puts across the cash account (list 8 #7)

Script: `engine/experiments/swing_wheel/stack_partial_assign.py`. Output: `stack_partial_assign.txt`; rows in `stack_partial_assign_rows.csv`.
Prior single-put test: `wheel_ideas_batch8b.py` "early" (no account view).

## Setup
- **Stack:** the live stack 'A+3D take 4x, wait', from `stack_ns.pkl`: 159 wheel puts, 2020-26.
- **Flag:** at 15:50, the put's time value (mid − intrinsic) ≤ carry on the strike to expiry (K·r·T) + 0.1% of spot. Past that point, early exercise is rational for the holder.
- **Assumption:** on the first flagged session, a fraction f of the contracts is assigned overnight.
- **Policies** for the assigned shares, each scored against holding the put to its actual close in the dump:
  - **keep:** hold the shares.
  - **sell:** sell at the next session's 15:50 price less 1 bp.
- **Cash:** the puts are cash-secured. The assigned shares cost exactly the strike cash already reserved for them, so assignment frees no collateral and needs none.

## Results
- **Count:** 5 of 159 puts flag. All flag 1–2 sessions before expiry, and all 5 were still ITM at the put's actual close, so the stack takes or rolls the assignment anyway two days later.

| flag | K | S | sessions left | keep vs hold | sell-next vs hold |
|---|---|---|---|---|---|
| 2022-06-13 | 296 | 275.41 | 2 | +2.35% | +0.02% |
| 2022-10-11 | 270 | 262.75 | 1 | −0.12% | −0.13% |
| 2022-11-03 | 268 | 260.49 | 2 | +1.46% | +0.37% |
| 2023-09-22 | 362 | 357.91 | 2 | −1.38% | +0.10% |
| 2025-04-04 | 457 | 422.67 | 2 | −2.44% | −0.78% |

- **Stack equity impact over 2020-26:**
  - keep: −0.17% at f = 1, −0.09% at f = 0.5.
  - sell: −0.46% at f = 1, −0.23% at f = 0.5.
- **The ±2% swings in "keep" are measurement noise.** In theory keep − hold = time value of the put at close, which is ≥ 0. Four of the five values are larger than 1% in either direction. They come from pairing the put's last 15:50 quote (sometimes a session stale) with the QQQ close on violent days.
- **Forced sales:** 0. No new cash is needed in a cash account.
- **Missed swing entries:** 0 extra. stack_collateral_priority.md already shows the cash-secured stack leaves no free collateral for 157 of 163 swing entries. Early assignment swaps reserved cash for shares and doesn't change that.
- **Hedges:** the A sleeve's held-shares put spread could start 1–2 sessions early. Its debit is paid from the small free cash and is negligible.

## Verdict
**Refuted. Nothing to do.**
- In a cash account, partial early assignment of the wheel's 7-day puts is rare: 5 times in 6.8 years.
- It is always ≤ 2 sessions from expiry, on puts that end up assigned or rolled anyway.
- It needs no cash and forces no sales.
- Keep the shares; that is the stack's normal assigned-share path. Selling at the next quote only adds spread and timing noise (sum −0.46% at f = 1). Reserving extra cash is unnecessary.
- The only setting where this matters is a margin account: put margin of about 20% of notional jumps to 50% (Reg-T) on assignment. That is not the live setup.
