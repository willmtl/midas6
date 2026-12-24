# Short-squeeze long entries at other times and in a hard-to-borrow universe: refuted

**Verdict: refuted.** Buying the stock earlier (the first alarm day, or a +15% / +25% move over 3 sessions), or buying the
second leg after a pullback, loses or breaks even in both halves. A hard-to-borrow universe (IBorrowDesk fee >= 20%, no
short-interest data needed) is worse than the squeeze alarm. Of 342 configurations with IS n >= 30, 3% have a positive median
IS and 3% OOS; one is positive in both, at +0.0% / +0.4% (noise).

Script: `engine/experiments/squeeze_entry3.py`. Raw output: `squeeze_entry3.txt` (rows csv not committed: 742k rows, rebuilt by the script).
Prior: [squeeze_entry](squeeze_entry.md) (log 188), [squeeze_entry2](squeeze_entry2.md) (logs 189, 191, 192, 194), [squeeze_fade](squeeze_fade.md) (logs 193, 195).

## Setup
- Universe on a session in the last 20: squeeze alarm above the IS top-0.5% or top-2% cut, any high-short-interest name, or a hard-to-borrow name (fee >= 20%).
- Entry, buy at the next open:
  - first day in the universe after 20 sessions out, before any move;
  - early: 3-session close gain >= +15% or +25%;
  - second leg: after a +40% / +100% 5-session run-up and a close 15% under the 5-session high, a close above the previous high.
- Exits on daily bars: stop -15% / -25% (gap fills at the open), target none / +30% / +60%, time 5 / 10 / 20 sessions. 0.2% round trip. Close >= $1, $1M daily volume, split windows dropped.

## Results (median per trade)
| config | IS | OOS |
|---|---|---|
| IS-best overall: top-2% alarm, early +25%, stop -25%, target +30%, 20d | +3.6% (n545) | -7.8% (n307) |
| high short interest, early +15%, same exits | +0.3% (n7,104) | -1.0% (n3,834) |
| high short interest, first day, same exits | +0.0% (n7,657) | +0.4% (n4,995) |
| top-0.5% alarm, second leg +40%, 10d | -1.8% (n110) | -1.2% (n69) |
| hard to borrow, early +15%, 5d | -2.5% (n1,358) | -3.5% (n658) |

Fees on the hard-to-borrow trades: median 35-37% a year, a sign of crowded shorts, but the longs still lose: the borrow
fee measures how costly the short is, not whether a squeeze is coming. The best OOS trades (REPL +118%, VERV +71%, PSTX
+199%) are real squeezes, but stops take the typical trade first.

## What this closes
With logs 188-194, every long entry tested (watchlist plus confirmation, intraday, options, early, first alarm, second leg,
hard-to-borrow names) fails out of sample. The squeeze is detectable (log 187, AUC 0.80) but its timing is not: about 1 alarm in
13 squeezes, and the gains come from a handful of trades the stops do not survive. The only live lead is the short after the peak (logs 193, 195), now paper-trading.
