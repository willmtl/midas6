# Two paths to the same QQQ price: sudden drop and rebound vs slow decline (List 12 #100, 2026-12-24)

Script `engine/experiments/list12_btc/two_paths.py` (raw `paths.txt`). Data: the live stack's daily equity
(`stack_iter_check.csv`, "A+3D take 4x, wait", 2020-03 to 2026-12), QQQ closes (yfinance).

**Setup**: 30-session windows in which QQQ ends down 2-10%. A window is a **V** if QQQ's low inside it is at least 7% under
its end level (a sudden drop, then a rebound). It is **slow** if the low is within 1% of the end (a grind lower). Windows are
kept at least 45 days apart. For each window: the stack's return over it, its max drawdown inside it, and the next 30 sessions.

**Result**:
| period | path | n | QQQ end median | stack window median (worst) | stack in-window max DD median | next 30 median |
|---|---|---|---|---|---|---|
| IS 2020-23 | V | 9 | -4.0% | +4.6% (-10.3%) | -3.5% | +2.3% |
| IS 2020-23 | slow | 11 | -2.8% | +3.1% (-3.4%) | -2.3% | +2.6% |
| OOS 2024+ | V | 3 | -7.3% | +5.2% (+1.7%) | -6.3% | +2.1% |
| OOS 2024+ | slow | 9 | -3.1% | +1.6% (-2.7%) | -2.0% | +4.2% |

- The stack ends a V window higher than a slow window in both periods, although QQQ ends lower in the V windows.
  The put wheel collects rich premium near the low, and the swing sleeve buys the rebound.
- The cost is the path. A V brings a deeper drawdown inside the window (-3.5% / -6.3% vs -2.3% / -2.0%), and it holds the only
  bad tail: 2020-09 (-10.3%, in-window DD -16.4%).
- A slow decline is mild for the stack: the worst slow window lost 3.4%.

**Verdict**: **Done, partial**. A sudden drop that rebounds is better for the stack's end result but carries the drawdown
tail. A slow decline is the mild case. QQQ end levels are not exactly matched, and the OOS V sample is only 3.

**Not done**: the requested split into assignments, hedge exits, re-entry and swing cash. That needs the stack simulator's trade
log, which runs in the backend container. This isolated worktree cannot run it, because `deck-stack exec` mounts the project
folder, not this worktree. Next step: rerun `stack_wf` for these 24 windows with trade logs and count assignments and re-entry
days per path.
