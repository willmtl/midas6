# Entry round 2: more pullback / beaten-down entries (2026-12-26)

Goal (user): "find more entry rule like this one for beat down stock or pullback". Today's rule is the 4% day swing signal with the
pullback10 entry: buy the next open after a close at least 3% below the signal close, within 10 sessions. All variants were fixed
before running. Exits are unchanged: +20% limit or market-on-close at the 21st session, no stop. IS 2017-23, OOS 2024+.
Code: backend/swing_dump.py ENTRY "round 2", engine/experiments/swing_wheel/swing_entry2.py (per trade), goal_entry2.py (main model).
Tables: swing_entry2.txt, goal_entry2.txt.

## 1. New entries on the 4% day signal (per trade, mean %, OOS in brackets)
| entry | IS n | IS mean | IS big win / big loss | OOS n | OOS mean | OOS big win / big loss |
|---|---|---|---|---|---|---|
| next open (old rule) | 249 | 7.7 | 35% / 6% | 67 | 4.0 | 15% / 6% |
| pullback 3% in 10 (live) | 135 | 9.9 | 47% / 7% | 45 | 11.9 | 49% / 2% |
| pullback 2% in 10 | 156 | 9.5 | 44% / 7% | 48 | 10.5 | 44% / 0% |
| pullback 5% in 15 | 119 | 9.4 | 45% / 10% | 38 | 12.1 | 47% / 0% |
| next open gaps 2% down | 56 | 15.0 | 71% / 0% | 20 | 8.0 | 20% / 5% |
| half the 4% day given back | 154 | 8.9 | 40% / 6% | 43 | 8.4 | 35% / 2% |
| close at or below the signal day low | 106 | 9.3 | 44% / 8% | 19 | 9.0 | 37% / 0% |
| 3 down closes | 99 | 7.7 | 36% / 9% | 30 | 9.9 | 43% / 3% |
| 2-day RSI < 10 | 78 | 8.1 | 40% / 9% | 23 | 9.4 | 39% / 4% |
| pullback then first up close | 133 | 8.7 | 43% / 8% | 45 | 10.7 | 44% / 2% |
| breakout above signal high (5 / 10) | 170 / 195 | 5.6 / 5.4 | ~20% / 7% | 35 / 49 | 1.7 / 3.4 | 14% / 8-9% |

- Pullback depth of 2, 3 or 5% gives the same result, so the live rule is not knife-edge.
- The gap-down open is the best entry IS (71% big wins, no big losses) but fades OOS (20 trades).
- Buying a breakout is worse than buying the dip.

## 2. Inside the main model (shares leg swapped, weights fixed, no refit, no margin)
| shares leg 4% entry | CAGR | Sharpe | DD | IS CAGR | OOS CAGR |
|---|---|---|---|---|---|
| pullback 3% in 10 (live) | 69.5 | 2.83 | -12.9 | 78.7 | 58.3 |
| pullback 5% in 15 | 69.7 | 2.84 | -12.8 | 79.4 | 58.0 |
| pullback 2% in 10 | 68.7 | 2.81 | -12.7 | 78.2 | 57.2 |
| gap-down open, else pullback 3% | 69.1 | 2.84 | -12.9 | 80.1 | 55.9 |
| gap-down open only | 66.1 | 2.72 | -12.4 | 75.9 | 54.3 |
| next open | 64.9 | 2.70 | -12.2 | 75.2 | 52.5 |
| live + capitulation reversal rule (below) | 65.8 | 2.61 | -14.6 | 73.8 | 55.9 |

No entry beats live. The gap-down variant gains IS but loses OOS. Keep pullback10.

## 3. Pullback entries on other beaten-down signals
- **50%-down rule** (scanner "BUY RSI first < 25"): pullback entries raise the IS mean (4.3 to 6.3-7.3) but not OOS (next open 12.8,
  pullbacks 9-11, only 12-27 trades). Big losses run 16-24% of trades, worst -47 to -62%. No change.
- **NEW capitulation reversal** (20-40% off the 252d high, -10% over the 5 sessions to yesterday, then a +3% day): with the pullback10
  entry, IS 9.3 mean (51% big wins, 11% big losses, n 217) and OOS 6.2 (40% / 17%, n 109). Next open is only 2.1 OOS, so the pullback
  entry helps again. In the main model, adding it to the shares leg costs 3.7 CAGR and 1.7 DD: it crowds the 20 slots with worse
  trades. Refuted as an add-on. Standalone sleeve: untested.
- **NEW 50-day reclaim** (20-40% off the high, first close above the 50-day average after 20 sessions below): about 0-2% per trade,
  big losses >= big wins for every entry. Refuted.

## Verdict
The pullback-after-signal entry is robust: it helps every beaten-down rule tested here, and depth 2-5% doesn't matter. None of the
new entries or signals improves the main model. Live stays as is.
