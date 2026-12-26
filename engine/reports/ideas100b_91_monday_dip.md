# Idea 91: Monday-morning dip buy

**Verdict: REFUTED.** Buying a Monday-morning QQQ dip at 10:30 worked in 2017-23 but not in 2024+, and the in-sample edge rests on the largest trades.

Dip = 10:30 price below the open; buy at 10:30, sell at the same day's close. Gross returns in bp.

| | IS 2017-23 | OOS 2024+ |
|---|---|---|
| Monday, dip > 0.3% | median +18.5, hit 57%, mean ex 10 best -14.7 (n 68) | median +1.5, hit 50% (n 30) |
| Tuesday-Friday, same rule (control) | median -6.0 | median +8.6 |
| Monday, any dip below the open | median +18.3, mean ex 10 best -5.7 | median +5.2, mean ex 10 best -16.7 |
| Every Monday (no dip condition) | median +15.0, hit 61% | median +5.2, hit 52% |

- Holding to Friday after a dip > 0.3%: IS median +111 bp (hit 69%) vs OOS +49 bp median but mean -23 bp. The OOS Tuesday control is better: median +65, mean +37.
- The IS Monday effect is the old weekend-dip pattern, and it has faded since 2024.
- Variants tried: 3 dip thresholds x 2 holds. None holds OOS.

## Output

```
days 2497 (2016-12-19 .. 2026-12-23); Mondays 468

== hold: 10:30 -> same-day close (bp)
  dip>0.0% IS 2017-23: Monday n 132 med   18.3 mean   11.7 p10   -100 p90   118 hit 58% exTop10   -5.7 | Tue-Fri n 704 med    1.4 mean   -3.3 p10   -121 p90    98 hit 51% exTop10   -8.5
  dip>0.0% OOS 2024+: Monday n  63 med    5.2 mean    6.0 p10    -79 p90    99 hit 52% exTop10  -16.7 | Tue-Fri n 298 med    1.1 mean   -8.0 p10   -106 p90    80 hit 51% exTop10  -15.3
  dip>0.3% IS 2017-23: Monday n  68 med   18.5 mean   18.1 p10   -120 p90   125 hit 57% exTop10  -14.7 | Tue-Fri n 361 med   -6.0 mean   -8.4 p10   -136 p90   116 hit 47% exTop10  -18.0
  dip>0.3% OOS 2024+: Monday n  30 med    1.5 mean    1.7 p10   -103 p90   100 hit 50% exTop10    1.7 | Tue-Fri n 173 med    8.6 mean   -6.4 p10   -121 p90   100 hit 53% exTop10  -18.9
  dip>0.7% IS 2017-23: Monday n  29 med    8.4 mean   24.5 p10   -125 p90   211 hit 55% exTop10   24.5 | Tue-Fri n 136 med  -21.7 mean  -16.2 p10   -162 p90   150 hit 40% exTop10  -40.6
  dip>0.7% OOS 2024+: Monday n  12 med    1.6 mean   -2.0 p10    -78 p90    51 hit 50% exTop10   -2.0 | Tue-Fri n  71 med    4.7 mean   -5.1 p10   -147 p90   100 hit 52% exTop10  -33.3
  every Monday IS 2017-23: n 325 med   15.0 mean    5.7 p10    -99 p90    99 hit 61% exTop10   -1.8
  every Monday OOS 2024+: n 143 med    5.2 mean    4.8 p10    -69 p90    86 hit 52% exTop10   -5.3

== hold: 10:30 -> last close of the week (bp)
  dip>0.0% IS 2017-23: Monday n 132 med   91.3 mean   73.4 p10   -263 p90   362 hit 66% exTop10   33.7 | Tue-Fri n 190 med   19.4 mean    5.1 p10   -275 p90   245 hit 53% exTop10  -22.4 (Tue)
  dip>0.0% OOS 2024+: Monday n  63 med   31.6 mean    1.3 p10   -338 p90   364 hit 62% exTop10  -78.1 | Tue-Fri n  80 med   41.4 mean   -6.2 p10   -312 p90   244 hit 56% exTop10  -55.0 (Tue)
  dip>0.3% IS 2017-23: Monday n  68 med  111.3 mean   93.6 p10   -246 p90   367 hit 69% exTop10   31.9 | Tue-Fri n  97 med  -10.8 mean  -11.2 p10   -353 p90   285 hit 47% exTop10  -66.1 (Tue)
  dip>0.3% OOS 2024+: Monday n  30 med   48.8 mean  -23.1 p10   -494 p90   376 hit 63% exTop10  -23.1 | Tue-Fri n  42 med   64.5 mean   36.8 p10   -303 p90   278 hit 60% exTop10  -54.7 (Tue)
  dip>0.7% IS 2017-23: Monday n  29 med   54.6 mean   44.3 p10   -284 p90   313 hit 62% exTop10   44.3 | Tue-Fri n  32 med  -16.2 mean    0.7 p10   -418 p90   417 hit 44% exTop10 -162.6 (Tue)
  dip>0.7% OOS 2024+: Monday n  12 med   78.0 mean   63.1 p10   -323 p90   390 hit 75% exTop10   63.1 | Tue-Fri n  18 med   94.1 mean   41.9 p10   -181 p90   260 hit 67% exTop10   41.9 (Tue)
  every Monday IS 2017-23: n 325 med   58.2 mean   34.4 p10   -335 p90   313 hit 60% exTop10   13.4
  every Monday OOS 2024+: n 143 med   31.6 mean   14.0 p10   -338 p90   373 hit 59% exTop10  -28.1
```
