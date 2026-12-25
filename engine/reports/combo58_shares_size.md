# Shares leg size in the 58.1% mix: 2% (live) vs 3% per trade

2026-12-25. Script `engine/experiments/swing_wheel/combo58_shares_size.py`, raw output `combo58_shares_size.txt`.
Rest of the mix fixed (guarded stack + pullback10 sleeve 1, buyback day trade .1, noise band .4); shares leg = pullback10
trades (4%-day + 3%-day), 171 trades since 2020. IS < 2024, OOS 2024+.

## Size grid

| per trade | full CAGR / Sharpe / DD | IS | OOS | worst day | peak shares gross |
|---|---|---|---|---|---|
| 0% | 50.0 / 2.80 / -11.3 | 51.9 / 3.02 / -7.2 | 47.5 / 2.55 / -9.3 | -4.7 | 0% |
| 2% (live) | 58.1 / 2.98 / -11.3 | 62.4 / 3.20 / -8.0 | 52.7 / 2.72 / -9.3 | -4.6 | 104% |
| 2.5% | 60.1 / 2.96 / -11.3 | 65.0 / 3.12 / -8.2 | 54.0 / 2.74 / -9.4 | -4.6 | 130% |
| 3% | 62.1 / 2.91 / -11.3 | 67.5 / 3.01 / -8.4 | 55.3 / 2.77 / -9.4 | -5.3 | 156% |
| 4% | 66.0 / 2.77 / -11.3 | 72.6 / 2.78 / -10.2 | 57.9 / 2.79 / -9.6 | -7.0 | 208% |

IS-picked size (max IS CAGR with IS DD >= -12%): 4%, so 3% is not an OOS-peeked choice; the rule itself just buys CAGR with leverage.

## Robustness, 3% vs 2%
- Drop best 20 trades: 59.6 / 2.93 vs 56.4 / 2.97; OOS CAGR 53.0 vs 51.2. Gain is not a few trades.
- By year: +22.0 points in 2020, +8.3 in 2025, -0.1..+4.5 other years. Ex-2020: CAGR 53.9 vs 51.7, Sharpe 2.97 vs 2.93.
- Bootstrap (2000 paired trade draws): CAGR higher 100% (p5..p95 +3.4..+4.5 points), OOS CAGR higher 100% (+1.8..+3.4),
  full Sharpe lower 99% (-0.15..-0.03), max DD equal (set by the stack, not the shares leg).

## Risk: clustered entries
Open shares trades per day: median 2, p95 7, max 52 (2020-04-07). 15 days with >= 34 open, all 2020-03-20..04-13:
shares leg 68%+ of equity at 2%, 102%+ at 3%, on top of the stack. The live advisor has no cap on shares leg total.

## Verdict
3% = more leverage on the same edge: +4 points CAGR (+2.2 ex-2020), Sharpe -0.07 full (driven by the 2020 cluster; ex-2020 slightly
up), DD unchanged. Not adopted yet; the cost is margin in a crash cluster (156% shares gross at the 2020 peak). Untested: 3% with a cap
on total shares leg gross.

Decision 2026-12-25 (user): stay at 2
Decision 2026-12-25 (user): stay at 2% per trade for now.
