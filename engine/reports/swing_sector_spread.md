# Sector ETF call spread when the swing slots are full (2026-12-23)

Script `engine/experiments/swing_wheel/swing_sector_spread.py`, full output `swing_sector_spread.txt`, rows `swing_sector_spread_rows.csv`.
The 4% day pullback10 trades are run through the live 5-slot rule (swing_sleeve.py): a signal is skipped while 5 trades are open.
An event is an entry day with >= 2 signals from one GICS sector (engine/experiments/swing_cluster/sectors.csv) and >= 1 of them skipped.
On each event, buy one sector-ETF call spread (XLK/XLF/XLV/XLI/XLY/XLP/XLE/XLB/XLU/XLRE/XLC) at 15:50 on the entry day: long strike nearest spot
at the ask, short nearest spot x 1.05 or x 1.10 at the bid, first expiration on or after the 21-session stop. Sell it at 15:50 on that session.
Every result is per $1 of premium.

- 2020-03+: 143 trades, 78 skipped by the slot rule. There are only **17 events, on 6 entry days** (2020-03 x several, one 2022 day, 2025-04-11).
  All are washout rebounds, so this is a 6-observation test.

| per $1 | ATM/+5% sum (IS / OOS) | median | win | ATM/+10% sum (IS / OOS) | median | win |
|---|---|---|---|---|---|---|
| call spread | +1.87 (+1.34 / +0.53) | +0.14 | 71% | +9.88 (+5.08 / +4.80) | +0.76 | 82% |
| $1 in ETF shares | +2.01 (+1.38 / +0.63) | +0.12 | 100% | same | | |
| entry net delta in ETF shares | +9.33 (+5.11 / +4.21) | +0.58 | 100% | +12.36 (+6.62 / +5.74) | +0.75 | 100% |
| skipped stocks' own trades (ref.) | +2.74 (+1.96 / +0.78) | +0.17 | 100% | | | |

- The spread beats skipping (0), but it is beaten by ETF shares at matched delta in both halves (excess -7.5 at +5%, -2.5 at +10%; median -0.47 / -0.16).
  The spread's only edge over skipping is long beta after a washout. Shares give the same beta without the spread cost or the -64..-70% worst case.
- Six entry days cannot separate an edge from luck. The positive sums come from three rebounds (2020-03, 2022, 2025-04).

Verdict: refuted as an options trade. If overflow signals should be used, buy the sector ETF at matched delta, not the spread.
That variant would need its own test with stack-level sizing, and 6 events are too few to adopt anything.
