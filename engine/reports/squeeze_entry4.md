# Short-squeeze long entries intraday (log 196 setups): refuted

**Verdict: refuted.** Buying intraday on the day after a log 196 setup (at the open, on a break of the prior day's high, on a break
of the 30-minute opening range, or on a 5% dip under the open) loses. Of 1,908 configurations with IS n >= 30, 2% have a positive
median IS and 0% OOS; 3 are positive in both halves, all "dip" entries, and they do not survive their neighbours.

Script: `engine/experiments/squeeze_entry4.py` (reuses `squeeze_entry3.events`, Polygon 5-minute bars). Output: `squeeze_entry4.txt`
(rows csv not committed, rebuilt from cached bars). Prior: [squeeze_entry3](squeeze_entry3.md) (log 196), intraday on the
confirmation day: [squeeze_entry2](squeeze_entry2.md) part (b) (log 189).

## Setup
- Events: log 196 setups (first day in the universe, early +15/25% in 3 sessions, second leg) on the top-0.5% and top-2% squeeze
  alarms and hard-to-borrow names (fee >= 20%); 12,624 events, 9,001 name-days, 12,589 with bars. All-high-SI universe skipped.
- Entry on the next day: open; PH (first bar above the trigger day's high); ORB (after 10:00, first bar above the 09:30-10:00 high);
  dip (first bar 5% under the open). No entries after 15:30.
- Exits: stop at the day's low so far or -15% / -25%; target none / +30% / +60%; time 1 (same-day close) / 5 / 10 / 20 sessions.
  Checked from the next 5-minute bar, then on daily bars. Costs 0.5% round trip at >= $5, 1.5% under.

## Results (median per trade)
| IS-best per entry | IS | OOS |
|---|---|---|
| open: top-2% early +25%, stop -25%, target +30%, 20 sessions | +3.0% (n545) | -6.9% (n311) |
| PH: same setup | +5.4% (n327) | negative |
| ORB: same setup | +4.3% (n313) | -7.4% (n165) |
| dip: top-0.5% early +25%, stop -25%, target +30%, 20 sessions | +12.7% (n120) | +0.2% (n76) |

- Same-day exits (time 1) lose in every cell (about -0.5% to -2%): no day trade in the squeeze.
- The one dip config with a positive median in both halves and a positive mean without the top 5% (top-0.5% alarm, early +25%, dip,
  stop -25%, target +30%, 10 sessions: IS median +3.1%, ex-top-5% mean +3.3%, n120; OOS +2.1%, +1.8%, n76; worst -28%) is isolated:
  target none or +60%, stop -15% or the day low, and the top-2% alarm version are all negative OOS (to -15%). It is the median landing
  between a -25% stop and a +30% target on a split outcome, not an edge. 3 of 1,908 configs positive in both halves is chance level.

## Forward test (log 199)
Chance is the expected verdict, but the dip config is the only long entry positive in both halves, so it is paper-tested rather than
dropped: `python -m engine.experiments.squeeze_entry4 paper` (run by the daily `squeeze-fade-paper-daily` Celery job, 23:10 weekdays)
appends each new top-0.5% alarm name up >= 25% in 3 sessions to `paper/squeeze_dip.jsonl` under the data root. Score it with this
backtest once 5-minute bars exist; it counts as a way in only if the forward median is positive on >= 30 signals (about 1 per week).
First run 2026-12-24: 3 signals (ABSI, YSS 2026-12-18; CCOI 2026-12-17).
