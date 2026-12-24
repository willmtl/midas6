# Multi-timeframe follow-up: value area, profile shape, footprint, DAX, 1-minute (2026-12-24)

Follow-up to [mtf_sweep_reclaim.md](mtf_sweep_reclaim.md) (Tom Vorwald, YouTube 7vVlKQRJ4lE), testing the parts that
report left out. Script `engine/experiments/mtf_profile.py`, raw output `mtf_profile.txt` and `mtf_profile_footprint.txt`.
1x, 1 bp a side, out at the close, entries before 15:00 US / 16:30 Xetra. Halves <2021 | 2021+ (DAX <2024 | 2024+).
Every setup is also split by the prior day's profile shape and by the 50-day average (190 cells in all).

- **1-minute**: same reclaim / acceptance at the prior day's low / high, on QQQ / SPY 1-minute closes (Polygon, 2017+).
- **Value area**: prior day's volume profile from 1-minute bars (volume spread over each bar's range, bins 0.05%),
  70% value area grown out from the point of control. Reclaim / acceptance at the value area low / high, and the
  80% rule (open outside value, two 30-minute closes back inside: trade to the opposite edge, else the close).
- **Profile shape**: P (point of control in the top third of the range), b (bottom third), D (middle).
- **DAX**: the video's own market. DAX index 5-minute bars (EODHD GDAXI.INDX, only from 2021, no volume, so the
  profile is time at price, i.e. classic market profile).
- **Footprint**: QQQ 5-minute prior-day low / high reclaims (1,192 events). Polygon trades from the sweep to the
  reclaim (last 30 minutes at most), tick-rule delta of the trades beyond the level. Absorption = aggressive
  selling below the low (or buying above the high) that still got reclaimed.

## Result: refuted, all parts
| setup | QQQ 1m <2021 / 2021+ | SPY 1m | DAX 5m |
|---|---|---|---|
| reclaim prior-day low (long) | +4.1 / -8.6bp t-1.7 | +0.7 / -6.9bp t-2.0 | +0.7 / -7.2bp t-1.8 |
| reclaim prior-day high (short) | -6.4 / -7.7 | +2.2 / -4.4 | -10.0 t-2.1 / -3.2 |
| reclaim value area low (long) | +4.0 / -6.1 | +4.2 / -3.4 | +5.7 / -9.1 t-2.0 |
| reclaim value area high (short) | -2.9 / -4.0 | -2.1 / -2.9 | -8.6 / -8.1 |
| acceptance below value area low (short) | -10.7 / +2.1 | -8.5 / -2.6 | -1.6 / +7.2 t+1.7 |
| 80% rule | -6.7 / -4.5 (win 60%) | -0.2 / -5.3 t-1.9 | -2.5 / +0.6 |

- The "spike and back" reclaim loses after 2021 on all three markets and on both timeframes. The DAX, his market,
  is no different.
- 80% rule: wins about 60% of the time but loses on average (small wins at the far edge, full losses to the close).
- Profile shape: the only lead is the next day after a b-shaped day (long open to close). QQQ +21bp t+2.4 <2021, but
  +1.7bp 2021+. SPY +6.0 / +4.8bp at t 0.9. DAX +10.1 / +7.9bp at t 1.3 / 1.0. Without the 5 best days it is
  negative in 2021+ everywhere. Not tradable. Could be re-checked if more DAX history turns up.
- Tails: no cell out of 190 is positive in both halves once the 5 best trades are removed.
- Footprint: absorption is the *worse* group. After 2021, prior-day low reclaims with absorption: -13.7bp t-2.3
  (n 267). Without absorption: -0.9bp (n 93). Prior-day high: -12.2 vs -6.2bp. Strong vs weak delta doesn't rescue
  either side. Shortcut: tick-rule signing, not quote (Lee-Ready) signing.

Not tested: DAX before 2021 and DAX futures (EODHD has neither, and no 1-minute data). Order book (no depth data).
