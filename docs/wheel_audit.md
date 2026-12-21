# QQQ wheel execution audit · 2026-12-21



The first four cases were reproduced with the [offline broker](../engine/tests/test_wheel_loop.py). The other four came from reviewing [wheel_live.py](../engine/live/wheel_live.py). These describe the baseline at 1544725. No live orders or production losses were observed in the review.



| Priority | Scenario | Baseline behavior | Regression target |

|---|---|---|---|

| P0 | Expiring short | Three $550 puts remained open while three more were sold under a $165,000 cap. Combined strike notional reached $330,000. | Wait for the position to disappear or a confirmed closing fill. Include calls in the overlap test. |

| P0 | Parked buyback | A draft buy for three contracts triggered a draft sale and replaced the roll record. | Only confirmed fills can advance the roll. Preserve state when a draft is parked. |

| P0 | Multiple accounts | Two $100,000 accounts sized one order for three $550 puts. | Bind orders to one account and refuse ambiguous sessions. |

| P0 | Missing spot | With no market price, an 18-day-old bar supported a new sale. | Require current market data and the previous session's completed bars. |

| P1 | Crossed market | A $4.50 bid and $4 ask passed the maximum-spread check. | Reject crossed, nonpositive and nonfinite quotes for entries and exits. |

| P1 | Cancellation | A two-second sleep substituted for confirmation. | Wait for terminal status. Halt on timeout and reconcile before resuming. |

| P1 | Emergency stop | Creating STOP during execution allowed further modifications. | Check before submission and during execution. Cancel outstanding work when stopped. |

| P1 | Session boundaries | Only startup weekday and time were checked. | Enforce the trading calendar, early closes and the cutoff during execution. |



Validate changes with offline tests before paper trading. Compare expiry timing against a replay with same-day replacement disabled. Record differences before using historical performance estimates for the revised policy.



## Implementation follow-up



The wheel now requires a single managed account and binds its state and orders to that account. Use a separate state directory for each account. A parked draft does not record a fill. Reconcile manually transmitted put sales with the original spot, bid and day before relying on automatic roll checks.



Expiry-day replacement waits for settlement unless the buyback fills. The replay uses `exp_same=False`. Historical same-day results do not establish performance for this rule. The fixed 15:30-16:00 New York window skips shortened sessions. A 30-second live ticker age limit applies at entry. A STOP file interrupts active order work. A cancellation timeout sets `unconfirmed` in wheel_state.json and blocks subsequent runs. Reconcile open orders, executions, positions and the local fill log before clearing that field.



Rebuild the wheel image for the exchange calendar dependency. Run `python -m pytest engine/tests/test_wheel_live.py engine/tests/test_wheel_loop.py` for offline coverage. Broker behavior and historical results require separate validation.


## Follow-up audit of the [overlay runner](../engine/live/overlays_live.py)

The runner handles the monthly protective put spread (S), weekly double calendar (D) and held-share put spread (A). The [offline scenarios](../engine/tests/test_overlays_run.py) exercise these corrections.

| Finding | Consequence | Correction |
|---|---|---|
| Missing put pair advanced the purchase reference | At a simulated spot of 600 the next day's valid pair was ignored. | Persist the pending purchase and update the reference only on fill or matching positions. |
| A drafted close counted as a fill | The old legs could disappear from state while still held. | Track the original legs until a fill or broker reconciliation. |
| Missing expiry quotes removed legs from a close | The order could close only part of the structure. | Retain the full position and flag manual review. An unquoted option can still be assigned. |
| Repeated first-session run | A newly purchased spread could be closed on the same day. | Exclude today's spread from another purchase cycle. |
| Minimum size forced one spread at zero equity | Missing balances could still produce an order. | Require finite positive equity for new positions. |

The runner also shares the wheel's active order monitor, checks account identity and market freshness, and requires matching later expirations for the two long calendar legs. The 4x exit still uses the quoted entry midpoint. Experiment 49 measures sensitivity to that assumption.
