# List 11 #6: PFF upside when preferreds fall but issuer senior credit stays stable

Script: `engine/experiments/pff_upside.py`; outputs `pff_upside.txt`, `pff_upside_rows.csv`.

## Test
- Issuer-level senior spreads (TRACE per issuer) are not on disk.
- Proxy: FRED BAA10Y (Moody's Baa yield minus the 10Y Treasury), daily. The ICE BBB OAS (BAMLC0A4CBBB) on FRED now starts only in 2023-12.
- Event: PFF's 5-session return falls in the bottom tenth of the past 2 years (past only). Events are non-overlapping, at least 10 sessions apart.
- "Stable credit" = BAA10Y up 5bp or less over the same 5 sessions; "credit widening" = up more than 5bp.
- Outcomes: PFF over 10 and 21 sessions (p10, p21), and PFF minus IEF × its rolling 1-year beta (x21, a duration hedge).
- Bars start 2019, so events run 2020-02..2026-11: 64 events, 46 of them with stable credit.

## Result (% per event)
| group | period | measure | n | median | win | sum | sum without top 10% |
|---|---|---|---|---|---|---|---|
| stable credit | IS 2020-23 | p21 | 29 | +1.35 | 62% | +14.6 | -4.9 |
| stable credit | IS 2020-23 | x21 | 29 | +1.55 | 62% | +10.7 | +10.9 |
| stable credit | OOS 2024+ | p21 | 17 | -0.97 | 29% | -10.4 | -6.1 |
| stable credit | OOS 2024+ | x21 | 17 | -0.71 | 29% | -12.1 | -17.0 |
| credit widening | IS 2020-23 | p21 | 12 | -0.08 | 50% | +2.0 | -25.7 |
| credit widening | OOS 2024+ | p21 | 6 | -0.50 | 50% | -3.2 | -0.9 |

- All PFF 21-session windows: median +0.19%.

## Verdict
**Refuted.** The stable-credit rebound works IS (duration-hedged median +1.55%, 62% win, holds without the top 10% of events). It reverses OOS (median -0.71%, 29% win): in 2024+, PFF drops with stable credit kept drifting lower, i.e. rate- or flow-driven.
- Options were not priced because the share effect failed OOS.
- The option-liquidity check (`python -m engine.experiments.pff_upside liq`: quarter-end PFF 15:50 chains via ThetaData) is written but was not run, since the share test failed first.

## Would unblock a better test
- Per-issuer senior CDS or TRACE spreads for PFF's top holdings (banks and insurers), to measure issuer credit instead of the BAA10Y index proxy.
- PFF bars before 2019, for a 2008-19 sample.
