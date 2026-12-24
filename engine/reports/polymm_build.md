# polymm build + first smoke backtest (2026-12-24)

Built polymm/ (see polymm/README.md): recorder, fair value, quoter, queue-aware paper exchange, backtest report, live runner (paper default; real orders untested). Recorder ran about 12 min (15:41-15:53 UTC, all 16 BTC/ETH/SOL/XRP 5m/15m markets, ~1.5 MB/min).

Smoke backtest, default params, full output below. **Not a result**: 12 windows, 9 officially resolved; total driven by one ETH 5m window (without the best 5%: -$9.36). Purpose: proves the pipeline runs end to end.

```
# polymm backtest

Params: half_spread=0.02, skew=0.03, size=50.0, max_inv=500.0, requote_ticks=2, step_ahead_queue=0, min_edge=0.005, stop_before_end_s=10.0, lat_ms=150, bn_lead_ms=0, vol_halflife_s=300.0, rebate_per_share=0.0

## Windows
- settled: 12 (9 on official resolution)
- total PnL $+96.09; median window $+0.00; p10 $+0.00; p90 $+22.83
- windows positive: 25%; best 5% of windows = $+105.45 of the total
- total without the best 5%: $-9.36
- first half: 6 windows, total $+0.00, median $+0.00
- second half: 6 windows, total $+96.09, median $+3.91

| market | windows | total | median | positive |
|---|---|---|---|---|
| btc 15m | 1 | +0.00 | +0.00 | 0% |
| btc 5m | 2 | -40.00 | -20.00 | 0% |
| eth 15m | 1 | +0.00 | +0.00 | 0% |
| eth 5m | 2 | +105.45 | +52.73 | 50% |
| sol 15m | 1 | +0.00 | +0.00 | 0% |
| sol 5m | 2 | +22.83 | +11.42 | 50% |
| xrp 15m | 1 | +0.00 | +0.00 | 0% |
| xrp 5m | 2 | +7.81 | +3.91 | 50% |

Binance-TWAP stand-in matches the official outcome in 1/1 windows.

## Fills
- 565 fills, 5583 shares
- markout 5 s per share: median -0.0070, p10 -0.0650, p90 +0.0650, against us 63%
- markout 30 s per share: median -0.0085, p10 -0.2150, p90 +0.1550, against us 53%
- markout 60 s per share: median +0.0550, p10 -0.3575, p90 +0.2400, against us 42%

By queue ahead when we joined (shares):

| bucket | fills | shares | median edge/sh | median 30 s markout/sh | $ at 30 s |
|---|---|---|---|---|---|
| 0 | 227 | 2298 | +0.0408 | -0.0085 | -8.32 |
| 1-500 | 199 | 1499 | +0.0388 | -0.0150 | -13.37 |
| 500-2000 | 73 | 972 | +0.0122 | +0.0550 | +38.31 |
| > 2000 | 66 | 814 | +0.0366 | -0.0085 | -12.28 |

By time to expiry (s):

| bucket | fills | shares | median edge/sh | median 30 s markout/sh | $ at 30 s |
|---|---|---|---|---|---|
| > 600 | 83 | 827 | +0.0488 | -0.0150 | +9.78 |
| 120-600 | 444 | 4201 | +0.0371 | -0.0050 | -1.84 |
| 30-120 | 38 | 554 | -0.0100 | -0.0085 | -3.59 |
| < 30 | 0 | 0 | +nan | +nan | +0.00 |
```
