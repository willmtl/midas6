# Options only on a second 4% day signal within 21 sessions vs the first signal: refuted (2026-12-24)

Script: `engine/experiments/swing_wheel/swing_options_l12.py 18`. Output: `swing_options_l12.txt`.
List 12 idea 18.

## Setup
- Signals: all 4% day swing entries from `swing_entry.csv`.
- First: no prior signal on the name within 63 sessions. Second: the same name signalled within the previous 21 sessions.
- Each gets an ATM / +20% call spread (ask/bid, EOD, 25-45 days out) and shares, both closed at that signal's own swing exit.

## Results
| | IS n / spread med / shares med | OOS n / spread med / shares med |
|---|---|---|
| first signal | 92 / +7.04 / +6.72 | 33 / +11.72 / +4.81 |
| second signal | 96 / -0.01 / +6.69 | 33 / +26.03 / +8.30 |

Spread values are per $ of premium; shares values are per $ of position.

## Verdict
Refuted. The second signal is worse IS (spread median -0.01 vs +7.04) and better OOS (+26.0 vs +11.7). The sign flips, and the shares medians are nearly identical. No reason to wait for a second qualification.

## Caveats
- The second-signal group overlaps in time with the first (the same move), so the two groups are not independent.
