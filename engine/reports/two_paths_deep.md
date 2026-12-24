List 12 #100 deep dive: same QQQ end price, different path. Follows engine/reports/two_paths_qqq.md (3-11 windows per group).
Part 1, synthetic: stack_synth_bear.stack() replayed on engineered QQQ paths, 20 warm-up sessions (+0.05%/day), a 30-session
window ending -8%, then 30 sessions at +0.05%/day. Paths: slow (straight line to -8%), V-12 / V-20 / V-30 (straight drop to
the low by session 8, straight rebound to -8%), late (flat 22 sessions, then the whole -8% in the last 8). Brownian-bridge
noise (1.2%/day, pinned at the window ends), 200 seeds per path. Two vol regimes: flat 30%, and 30% + 1.0 x drawdown from
the peak (VXN-like spike). Each leg's share = stack minus stack without that leg, same path.
Part 2, real: live stack equity (stack_iter_check "A+3D take 4x, wait", 2020-03+) on every rolling 30-session window where
QQQ ends -2..-10%, bucketed by path depth (low under the end, as % of start); slope of stack return on depth with QQQ's end
return held fixed, fitted on non-overlapping windows for each of the 30 start offsets (range shown, not one pooled t-stat).
shortcut: synthetic stack has no swing sleeve, flat vol across strikes (no skew); real windows overlap heavily (few episodes).
  deck-stack exec backend -- env PYTHONPATH=/app python -u engine/experiments/two_paths_synth.py
```
Part 1, synthetic (window ends -8% in every path; % of equity)
| vol | path | stack window median (p10 / worst) | in-window DD median (p10) | next 30 median | wheel alone median | A leg | double calendar | H leg |
|---|---|---|---|---|---|---|---|---|
| flat | slow | +3.1 (-0.4 / -10.0) | -1.2 (-3.4) | +0.4 | +1.6 | +0.0 | -0.8 | +2.3 |
| flat | late | -0.4 (-4.5 / -9.8) | -2.5 (-5.8) | +3.3 | -0.7 | +0.0 | -1.1 | +1.6 |
| flat | V-12 | -1.7 (-6.6 / -12.4) | -6.4 (-10.6) | +0.2 | -3.2 | +0.2 | -2.1 | +3.0 |
| flat | V-20 | -10.8 (-16.1 / -23.6) | -15.7 (-19.4) | +0.1 | -10.0 | +0.1 | -3.5 | +2.6 |
| flat | V-30 | -21.9 (-27.7 / -35.6) | -27.2 (-30.1) | +0.0 | -17.5 | +0.1 | -6.4 | +1.6 |
| spike | slow | +5.8 (+2.0 / -3.3) | -0.9 (-2.2) | +1.0 | +2.9 | +0.0 | +0.7 | +2.2 |
| spike | late | +2.2 (-2.2 / -7.2) | -1.7 (-4.4) | +4.5 | +0.2 | +0.0 | +0.8 | +1.2 |
| spike | V-12 | +0.9 (-3.3 / -9.5) | -5.0 (-8.5) | +0.6 | -1.5 | +0.3 | -0.8 | +2.8 |
| spike | V-20 | -7.4 (-11.4 / -17.1) | -13.2 (-16.6) | +0.4 | -8.0 | +0.3 | -2.4 | +2.4 |
| spike | V-30 | -15.9 (-21.4 / -28.3) | -24.0 (-27.1) | +0.3 | -14.8 | +0.4 | -3.4 | +1.6 |

Part 2, real stack 2020-03+
| period | depth bucket | windows (episodes) | QQQ end median | stack window median (p10) | in-window DD median | next 30 median (p10) |
|---|---|---|---|---|---|---|
| IS 2020-23 | <1.5% | 59 (10) | -4.7 | +0.5 (-2.7) | -3.6 | +3.8 (-1.0) |
| IS 2020-23 | 1.5-4% | 56 (9) | -4.3 | +2.7 (-1.4) | -3.3 | +1.2 (-2.0) |
| IS 2020-23 | 4-7% | 47 (10) | -4.8 | +3.0 (-2.6) | -3.0 | +2.9 (-1.7) |
| IS 2020-23 | >7% | 13 (8) | -3.1 | +4.8 (-9.1) | -3.5 | +2.3 (-0.6) |
  IS 2020-23: stack return per 1 pt of depth (QQQ end fixed), over 28 offsets: median +0.60, range -1.67..+4.83
| OOS 2024+ | <1.5% | 53 (8) | -4.4 | +3.6 (-1.7) | -1.4 | +4.2 (+1.2) |
| OOS 2024+ | 1.5-4% | 39 (6) | -3.5 | +2.1 (-4.9) | -3.4 | +3.3 (+0.3) |
| OOS 2024+ | 4-7% | 15 (6) | -4.2 | +3.4 (-1.7) | -2.6 | +0.7 (-1.2) |
| OOS 2024+ | >7% | 15 (2) | -3.5 | +1.2 (-0.1) | -6.3 | +0.5 (-0.4) |
  OOS 2024+: stack return per 1 pt of depth (QQQ end fixed), over 20 offsets: median +0.03, range -1.47..+2.03
```

## Verdict (2026-12-24)
- Real stack: no reliable path effect. With QQQ's end held fixed, the slope on path depth is +0.60 per point IS but its sign flips
  across start offsets (-1.67..+4.83), and +0.03 OOS. The first pass's "V ends higher" (two_paths_qqq.md) was a 3-11 window artefact.
  The deepest IS bucket (>7%) has the best median (+4.8%) and the worst p10 (-9.1%): one or two episodes carry both tails.
  OOS deep paths: 2 episodes only, so nothing to conclude.
- Synthetic replay disagrees sharply: same -8% end, the stack loses more the deeper the V (flat vol: slow +3.1%, V-12 -1.7%,
  V-20 -10.8%, V-30 -21.9%; vol spike softens it, not the sign). Almost all of it is the wheel alone (V-20 -10.0%): puts assigned
  on the way down, then 0.5-delta calls sold on down days near the low get called away on the rebound, so the book owns the
  drop and gives up the recovery. H adds +1.6..+3.0 in every path; the double calendar loses in V paths (-2.1..-6.4) and is
  flat in slow ones. A is about 0.
- Why the two disagree: the real stack never saw a V deeper than about 10% inside 30 sessions after 2020-03; the synthetic wheel
  sells calls at 0.5 delta on every down day, flat vol, no skew, no swing sleeve, no gates.
- Lead (not a change): check the live wheel's call strike right after a fast drop. If it sells near the money at the low, a
  V rebound calls the shares away. Candidate rule to test in the backend simulator: after a drawdown of 10%+ in 8 sessions,
  sell calls no closer than the assignment strike, or skip calls until a rebound. Needs the trade log, not stack equity.
