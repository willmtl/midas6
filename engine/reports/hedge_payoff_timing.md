# Score hedges by when the payoff arrives vs the basket drawdown trough (List 12 #98, 2026-12-24)

Script `engine/experiments/list12_btc/hedge_timing.py` (raw `hedge_timing.txt`).

**Basket**: daily all-in equity of the live stack ("A+3D take 4x, wait" in `stack_iter_check.csv` from the stack_wf
dumps), 2020-03 to 2026-12.

**Hedges**, each rolled on the first session of every month:
- QQQ 95% put, about 35 DTE.
- QQQ 95/85 put spread, about 35 DTE.
- Both are sized to 0.3% of equity per month on real 15:50 QQQ chains: buy at the ask, mark at mid, exit at the bid.
  At expiry or on a missing quote they settle at intrinsic.
- Unfunded references: GLD long and TLT long, each at 10% of equity.

**Scoring**:
- Episodes are stack drawdowns deeper than 5% (10 episodes: 5 IS before 2024, 5 OOS).
- For each episode: hedge P&L from peak to trough ("in time") and from trough to recovery ("late"), both as a share of
  the episode's dollar loss.
- This is compared with the calendar-month view: what the hedge adds in the 8 worst stack months.

**Result (median share of the drawdown loss paid back)**:
| hedge | by trough IS | by trough OOS | after trough IS | after trough OOS | total P&L | 8 worst months |
|---|---|---|---|---|---|---|
| QQQ 95% put | +6.1% | +11.4% | -17.3% | -8.9% | -136k | -8.0% |
| QQQ 95/85 put spread | +9.0% | +10.0% | -15.8% | -8.2% | -128k | -6.8% |
| GLD long 10% | -0.4% | -1.5% (worst -19.9%) | -2.2% | +9.2% | +68k | +13.1% |
| TLT long 10% | - | -0.4% | - | +1.2% | -20k | -7.6% |

**Findings**:
- The puts are the only hedges that pay **before** the trough: about 6-11% of the loss, in both halves. They then give
  back more than that between the trough and recovery, through decay, the IV crush as the market recovers, and the
  monthly roll. Calendar-month scoring makes this invisible: the puts look like a pure drag (-8% in the worst months)
  because the trough-to-recovery bleed lands in the same months.
- The timing score therefore matters for exits: the value is real only if the put is monetized near the trough. A put
  exit rule at the trough is the follow-up, but it needs a trough signal (for example, sell when the stack drawdown first
  exceeds 5%, or when VIX spikes). As held, the puts lose.
- GLD helps on monthly P&L (+13% of the worst months' loss, +68k total) but mostly **after** the trough (OOS +9.2%). It
  is a recovery-phase diversifier, not a crash hedge. In one OOS episode it lost 19.9% of the loss before the trough.
- TLT does nothing in either window.

**Verdict**: **Supported as a scoring method, no hedge adopted**. Trough-timing scoring separates "pays in time" (QQQ puts,
+6 to +11% before the trough, both halves) from "pays late" (GLD). Monthly scoring hides that. No hedge as held adds value.
Next: a monetize-at-drawdown-trigger rule for the put spread, scored on the same 10 episodes. With 5 episodes per half,
this is thin.
