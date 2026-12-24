# Hedge-first vs short-first vs simultaneous entry (List 12 #5)

Code: `engine/experiments/list12_exec/intraday.py`, `leg_order2.py`. Data: chain5m QQQ 5-minute snapshots 2020-2026.

**Test.** A 0.20 / 0.10 |delta| put credit spread (3-12 DTE) picked at 15:35. Simultaneous: both legs at 15:50 (short at
bid, long at ask). Hedge-first: long at the 15:35 ask, short at the 15:50 bid. Short-first: short at the 15:35 bid, long
at the 15:50 ask. A second leg with no firm quote at 15:50 is abandoned (first leg closed at its natural).

**Second leg not firm at 15:50 (% of days):**

| year | hedge-first abandons | short-first abandons | both firm |
|---|---|---|---|
| 2020 | 11.7 | 25.3 | 70.4 |
| 2021 | 42.9 | 26.4 | 48.2 |
| 2022 | 52.1 | 43.8 | 33.4 |
| 2023 | 29.3 | 27.3 | 60.6 |
| 2024 | 6.8 | 4.7 | 92.5 |
| 2025 | 2.0 | 6.8 | 93.2 |
| 2026 | 2.5 | 2.1 | 96.1 |

**Entry credit vs simultaneous, per $100 of width, days both legs firm (1500 of 2195):**

| | n | q10 | q50 | q90 | win | mean |
|---|---|---|---|---|---|---|
| hedge-first IS | 682 | -1.25 | 0.00 | +1.20 | 43.5% | +0.03 |
| hedge-first OOS | 818 | -1.08 | 0.00 | +1.15 | 45.4% | +0.04 |
| short-first IS | 682 | -1.83 | +0.57 | +3.00 | 61.7% | +0.49 |
| short-first OOS | 818 | -1.78 | +0.39 | +2.50 | 59.4% | +0.32 |

Simultaneous entry credit: median 10.2 (IS) and 10.75 (OOS) per $100 width; |15:35 -> 15:50 spot move| median 0.087%
IS, 0.061% OOS.

**Verdict: refuted for hedge-first (no gain, median 0). Short-first is a small lead, not adopted.** Short-first collects
about 4-5% more credit at the median (15 minutes of decay on the short leg, which is worth more than on the wing), but
the q10 gives back 1.8 per $100 and in 2020-23 the wing had no firm quote at 15:50 on 25-44% of days, leaving a naked
short to buy back. Legging only adds variance. The live wheel sells single puts, so this matters only for spread entries.
