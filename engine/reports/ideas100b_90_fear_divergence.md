# Idea 90: fear-price divergence at 11:00

**Verdict: REFUTED.** When QQQ is down at 11:00 but VXN is below yesterday's close, buying QQQ to the close does not pay. The setup is rare, and its mean rests on one day.

Data: VXN and VIX intraday 5-minute bars were fetched from EODHD for this test (VXN from 2020-10, VIX from 2020-02) into `engine/.cache/vol_idx5m`.

QQQ down 0.7% or more at 11:00 with VXN down, 11:00 to close:

| | n | Median | Mean | Hit | Mean ex top quarter |
|---|---|---|---|---|---|
| IS | 8 | -4.5 bp | +40 bp | 38% | -28 bp |
| OOS 2024+ | 4 | -8.3 bp | -19 bp | 50% | |

- The IS mean is one day, 2022-10-13 (the CPI reversal, +396 bp).
- Control (same QQQ drop, VXN up): IS median +4.7, OOS -11.1.
- VIX version (more days), QQQ down 0.7%+:
  - VIX down: IS median +9.8 (hit 50%, n 22) vs OOS -47.9 (hit 33%, n 12).
  - VIX up: IS -2.8, OOS -5.5.
- Thresholds 0.5% / 1.0% show the same pattern: no median edge in both halves.
- Variants tried: 3 thresholds x 2 volatility indexes.

## Output

```

== VXN: days 1514 (2020-10-13 .. 2026-12-23)
  QQQ <= -0.7% at 11:00, IS <2024: VXN down n   8 med   -4.5 mean   40.3 p10   -91 p90   183 hit 38% ex-top  -27.6 | VXN up n 169 med    4.7 mean    0.5 p10  -121 p90   107 hit 51% ex-top  -14.2
  QQQ <= -0.7% at 11:00, OOS 2024+: VXN down n   4 med   -8.3 mean  -19.3 p10   -88 p90    40 hit 50% ex-top  -39.2 | VXN up n 131 med  -11.1 mean  -11.8 p10  -100 p90    72 hit 46% ex-top  -26.1
  QQQ <= -0.5% at 11:00, IS <2024: VXN down n  14 med    5.2 mean   29.9 p10  -115 p90   135 hit 50% ex-top  -22.5 | VXN up n 205 med    5.5 mean   -2.4 p10  -141 p90   109 hit 52% ex-top  -15.8
  QQQ <= -0.5% at 11:00, OOS 2024+: VXN down n   9 med   39.9 mean   12.5 p10   -65 p90    74 hit 67% ex-top   -6.3 | VXN up n 153 med   -6.3 mean  -11.2 p10   -98 p90    72 hit 46% ex-top  -23.2
  QQQ <= -1.0% at 11:00, IS <2024: VXN down n   4 med   42.1 mean  109.5 p10   -32 p90   305 hit 50% ex-top   13.9 | VXN up n 120 med   15.0 mean    7.4 p10  -112 p90   110 hit 56% ex-top  -13.3
  QQQ <= -1.0% at 11:00, OOS 2024+: VXN down n   0 | VXN up n  96 med    2.5 mean   -4.7 p10   -98 p90   107 hit 51% ex-top  -24.0
  all days 11:00 -> close, IS <2024: n 795 med    9.2 mean    3.9 p10  -110 p90   106 hit 56% ex-top   -0.3
  all days 11:00 -> close, OOS 2024+: n 719 med    6.7 mean    0.9 p10   -80 p90    72 hit 56% ex-top   -3.4
  divergence days (0.7%): 201106:+91 211213:-74 220805:-2 221013:+396 221026:-131 221202:+91 221219:-42 230621:-7 240221:+40 251030:-56 260604:+40 260616:-101

== VIX: days 1678 (2020-02-27 .. 2026-12-23)
  QQQ <= -0.7% at 11:00, IS <2024: VIX down n  22 med    9.8 mean   48.3 p10  -104 p90   251 hit 50% ex-top  -19.3 | VIX up n 188 med   -2.8 mean  -10.9 p10  -157 p90   123 hit 49% ex-top  -24.6
  QQQ <= -0.7% at 11:00, OOS 2024+: VIX down n  12 med  -47.9 mean  -37.6 p10  -101 p90    42 hit 33% ex-top  -72.1 | VIX up n 128 med   -5.5 mean   -7.5 p10  -100 p90    72 hit 47% ex-top  -24.1
  QQQ <= -0.5% at 11:00, IS <2024: VIX down n  33 med   -0.5 mean   19.7 p10  -130 p90   156 hit 48% ex-top  -44.1 | VIX up n 224 med    1.7 mean   -9.2 p10  -160 p90   132 hit 50% ex-top  -21.1
  QQQ <= -0.5% at 11:00, OOS 2024+: VIX down n  19 med   -1.8 mean  -17.6 p10   -99 p90    53 hit 47% ex-top  -41.6 | VIX up n 152 med   -4.6 mean   -6.3 p10   -99 p90    72 hit 48% ex-top  -20.0
  QQQ <= -1.0% at 11:00, IS <2024: VIX down n  12 med   36.6 mean   98.9 p10   -68 p90   383 hit 67% ex-top    7.3 | VIX up n 139 med    2.8 mean  -11.0 p10  -162 p90   123 hit 51% ex-top  -29.6
  QQQ <= -1.0% at 11:00, OOS 2024+: VIX down n   5 med   11.8 mean    9.1 p10   -66 p90    86 hit 60% ex-top  -17.6 | VIX up n  93 med    1.5 mean   -0.7 p10   -99 p90   112 hit 51% ex-top  -23.3
  all days 11:00 -> close, IS <2024: n 946 med   10.2 mean    3.8 p10  -120 p90   112 hit 57% ex-top   -0.0
  all days 11:00 -> close, OOS 2024+: n 732 med    7.5 mean    1.6 p10   -80 p90    72 hit 56% ex-top   -3.0
  divergence days (0.7%): 200318:+41 200323:+108 200403:-46 200714:+162 200918:-39 201022:+74 201106:+91 210305:+261 211216:-161 220414:-108 220504:+465 220516:+33 220805:-2 221013:+396 221026:-131 221027:-71 221116:+21 221202:+91 221219:-42 221228:-54 230621:-7 230809:-18 240530:-31 240531:+116 240711:-84 250313:-89 251030:-56 260604:+40 260616:-101 260701:-39 260702:-98 260728:+42 261016:-162 261029:+12
```
