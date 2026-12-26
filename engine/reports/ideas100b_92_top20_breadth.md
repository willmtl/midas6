# Idea 92: top-20 intraday breadth divergence

## Verdict: REFUTED

Breadth = the share of the point-in-time top 20 (engine/.cache/top100_pit.json, limited to the 34 large Nasdaq names with EODHD 5m bars;
median 20 names per day) above the prior close at 15:00 ET, vs QQQ's own move since the prior close. QQQ outcome 15:30 -> close
(30 minute decision lag) and 15:00 -> close. 1,544 days, 2020-10 to 2026-12.

- Breadth and QQQ move together (correlation +0.87), so divergence days are rare: 21-40 per half at 50%, and 1-4 at 35/65%.
- Hidden strength (QQQ down, breadth above 50%), 15:30 -> close: IS 2020-23 median +9.3 bp (hit 62%, n 21) vs OOS 2024+ -0.6 bp
  (hit 49%, n 35, p10 -51). 15:00 -> close: +11.7 vs -5.2 bp. The sign flips out of sample.
- Narrow rally (QQQ up, breadth below 50%), 15:30 -> close: IS -1.9 bp vs OOS +0.7 bp, the same as all days (-1.9 / +0.6).
- The larger cells just follow the base rate. Broad selloff: IS -3.1 bp vs OOS +3.2 bp, the same flip as all days.
- The top-10-days drop changes nothing; the divergence cells have no outliers driving them.
- Variants tried: 2 thresholds x 2 outcome windows. Nothing holds in both halves.

## Output

```
5m names: 34
days 1544 (2020-10-13 .. 2026-12-23), names per day median 20
corr(breadth, QQQ to 15:00) +0.87

=== thresholds: narrow rally = QQQ up & breadth < 50%; hidden strength = QQQ down & breadth > 50% (bp)
 outcome 15:30->close
  narrow rally     IS 2020-23: n   30 med   -1.9 p10  -36.9 p90  +24.3 hit 47% mean   -5.0 | ex-top10 mean   -5.0 med   -1.9
  narrow rally     OOS 2024+: n   40 med   +0.7 p10  -15.8 p90  +24.0 hit 52% mean   +2.7 | ex-top10 mean   +2.7 med   +0.7
  broad rally      IS 2020-23: n  410 med   -1.1 p10  -29.5 p90  +32.1 hit 49% mean   -0.2 | ex-top10 mean   -0.0 med   -1.1
  broad rally      OOS 2024+: n  362 med   -0.1 p10  -22.5 p90  +20.4 hit 49% mean   -1.6 | ex-top10 mean   -0.3 med   +0.1
  hidden strength  IS 2020-23: n   21 med   +9.3 p10   -7.6 p90  +29.7 hit 62% mean  +12.1 | ex-top10 mean  +12.1 med   +9.3
  hidden strength  OOS 2024+: n   35 med   -0.6 p10  -51.2 p90  +21.4 hit 49% mean   -7.2 | ex-top10 mean   -7.2 med   -0.6
  broad selloff    IS 2020-23: n  341 med   -3.1 p10  -46.8 p90  +36.4 hit 45% mean   -2.8 | ex-top10 mean   -3.2 med   -3.1
  broad selloff    OOS 2024+: n  304 med   +3.2 p10  -31.8 p90  +40.7 hit 56% mean   +3.8 | ex-top10 mean   +3.8 med   +3.2
  all days         IS 2020-23: n  803 med   -1.9 p10  -36.6 p90  +33.2 hit 47% mean   -1.2 | ex-top10 mean   -1.7 med   -2.1
  all days         OOS 2024+: n  741 med   +0.6 p10  -28.2 p90  +30.5 hit 52% mean   +0.6 | ex-top10 mean   +1.3 med   +0.7
 outcome 15:00->close
  narrow rally     IS 2020-23: n   30 med   +0.7 p10  -52.7 p90  +29.0 hit 53% mean   -5.2 | ex-top10 mean   -5.2 med   +0.7
  narrow rally     OOS 2024+: n   40 med   -1.0 p10  -21.8 p90  +25.8 hit 42% mean   +2.4 | ex-top10 mean   +2.4 med   -1.0
  broad rally      IS 2020-23: n  410 med   +1.6 p10  -32.2 p90  +44.5 hit 52% mean   +2.8 | ex-top10 mean   +1.8 med   +0.8
  broad rally      OOS 2024+: n  362 med   +0.9 p10  -26.4 p90  +26.0 hit 52% mean   -1.4 | ex-top10 mean   +0.4 med   +1.3
  hidden strength  IS 2020-23: n   21 med  +11.7 p10  -35.9 p90  +52.9 hit 67% mean  +16.4 | ex-top10 mean  +16.4 med  +11.7
  hidden strength  OOS 2024+: n   35 med   -5.2 p10  -43.0 p90  +24.7 hit 40% mean   -4.7 | ex-top10 mean   -4.7 med   -5.2
  broad selloff    IS 2020-23: n  341 med   -4.4 p10  -65.2 p90  +40.5 hit 43% mean   -7.8 | ex-top10 mean   -6.7 med   -3.6
  broad selloff    OOS 2024+: n  304 med   +2.7 p10  -41.8 p90  +47.9 hit 54% mean   +0.9 | ex-top10 mean   +2.0 med   +2.8
  all days         IS 2020-23: n  803 med   -0.5 p10  -53.3 p90  +42.3 hit 49% mean   -1.7 | ex-top10 mean   -1.8 med   -0.5
  all days         OOS 2024+: n  741 med   +0.7 p10  -35.7 p90  +33.6 hit 52% mean   -0.4 | ex-top10 mean   +0.1 med   +0.7

=== thresholds: narrow rally = QQQ up & breadth < 35%; hidden strength = QQQ down & breadth > 65% (bp)
 outcome 15:30->close
  narrow rally     IS 2020-23: n    4
  narrow rally     OOS 2024+: n    1
  broad rally      IS 2020-23: n  436 med   -1.1 p10  -29.6 p90  +31.2 hit 49% mean   -0.5 | ex-top10 mean   -0.4 med   -1.1
  broad rally      OOS 2024+: n  401 med   +0.0 p10  -21.2 p90  +21.1 hit 50% mean   -1.1 | ex-top10 mean   -0.0 med   +0.2
  hidden strength  IS 2020-23: n    3
  hidden strength  OOS 2024+: n    2
  broad selloff    IS 2020-23: n  359 med   -2.7 p10  -45.9 p90  +36.5 hit 45% mean   -2.0 | ex-top10 mean   -2.4 med   -2.7
  broad selloff    OOS 2024+: n  337 med   +1.9 p10  -32.9 p90  +39.8 hit 55% mean   +2.6 | ex-top10 mean   +2.7 med   +1.9
  all days         IS 2020-23: n  803 med   -1.9 p10  -36.6 p90  +33.2 hit 47% mean   -1.2 | ex-top10 mean   -1.7 med   -2.1
  all days         OOS 2024+: n  741 med   +0.6 p10  -28.2 p90  +30.5 hit 52% mean   +0.6 | ex-top10 mean   +1.3 med   +0.7
 outcome 15:00->close
  narrow rally     IS 2020-23: n    4
  narrow rally     OOS 2024+: n    1
  broad rally      IS 2020-23: n  436 med   +1.0 p10  -33.5 p90  +43.1 hit 52% mean   +2.2 | ex-top10 mean   +1.3 med   +0.7
  broad rally      OOS 2024+: n  401 med   +0.6 p10  -24.7 p90  +25.9 hit 51% mean   -1.0 | ex-top10 mean   +0.2 med   +0.7
  hidden strength  IS 2020-23: n    3
  hidden strength  OOS 2024+: n    2
  broad selloff    IS 2020-23: n  359 med   -3.5 p10  -65.1 p90  +40.8 hit 45% mean   -6.4 | ex-top10 mean   -6.5 med   -3.1
  broad selloff    OOS 2024+: n  337 med   +1.9 p10  -42.7 p90  +46.1 hit 53% mean   +0.3 | ex-top10 mean   +1.1 med   +1.9
  all days         IS 2020-23: n  803 med   -0.5 p10  -53.3 p90  +42.3 hit 49% mean   -1.7 | ex-top10 mean   -1.8 med   -0.5
  all days         OOS 2024+: n  741 med   +0.7 p10  -35.7 p90  +33.6 hit 52% mean   -0.4 | ex-top10 mean   +0.1 med   +0.7
```
