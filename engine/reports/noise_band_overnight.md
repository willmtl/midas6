# Noise-band momentum: hold the close position overnight? (2026-12-25)

Script `engine/experiments/noise_band_overnight.py`, output `noise_band_overnight.txt`. Paper rule (hourly checks, 0.3 bp a side); the side still open at the bell, held from the close to the next open, 0.3 bp a side extra.

| | n | mean bp | median bp | win | sum without top 5 |
|---|---|---|---|---|---|
| QQQ overnight, every day, IS / OOS | 992 / 731 | +2.6 / +8.2 | +7.3 / +12.5 | | |
| long at close, IS | 178 | +12.1 | +11.2 | 61% | +8.6% |
| long at close, OOS | 121 | +8.6 | +7.0 | 61% | +3.7% |
| short at close, IS | 128 | +9.3 | +1.4 | 50% | -7.2% |
| short at close, OOS | 105 | -16.2 | -15.6 | 43% | -29.6% |

## Verdict
- Holding shorts overnight loses (OOS median -15.6 bp, negative without top 5 in both periods): close them.
- Holding longs overnight makes money, but the median is the same as QQQ's plain overnight drift on any day (IS +11.2 vs +7.3, OOS +7.0 vs +12.5): no edge from the signal, just QQQ's overnight premium, plus overnight gap risk and margin interest on the borrowed part.
- Keep the backup close order at the bell. Overnight QQQ drift is a separate idea, not a noise-band extension.
