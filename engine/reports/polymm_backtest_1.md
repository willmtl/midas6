# polymm first backtest: 18.5 h of recording, default parameters (2026-12-25)

Data: polymm-recorder 2026-12-24 ~22:00 UTC to 2026-12-25 ~16:30 UTC (holiday trading only), 1524 settled windows,
16 markets. Run: `python3 backtest.py data/2026-12-2*.jsonl.gz` (16 min).

## Verdict for the default parameters: loses, consistently
- Median window -$14; both halves negative (-$14.1k, -$10.6k); every market negative except xrp 5m (median +$0.18).
- Not a tail story: 41% of windows positive; removing the best 5% makes it worse (-$39.8k).
- Cause: adverse selection. Quoted edge ~+2 cents/share, 30 s markout -1.5 cents, 30-120 s before expiry -3.5 cents;
  57-61% of fills move against us. Takers know the Binance move before we requote (lat 150 ms, no Binance lead).
- Rough significance: mean ~-$16/window, spread p10..p90 -$123..+$85, so about -0.15 Sharpe per window; with ~500
  effective windows that is t about -3. More data will not rescue this parameter set.
- Binance-TWAP stand-in matched the official outcome in 1102/1132 windows (97.3%): 30 mismatches, all near the strike,
  where fair value matters most.

## What this changes
The data question becomes a parameter question: does any setting (wider spread, pull earlier before expiry, a faster
feed via bn_lead_ms, xrp only) beat the adverse selection on the second half? Holiday caveat: thin books may differ
from January.

## Full report
```
# polymm backtest

Params: half_spread=0.02, skew=0.03, size=50.0, max_inv=500.0, requote_ticks=2, step_ahead_queue=0, min_edge=0.005, stop_before_end_s=10.0, lat_ms=150, bn_lead_ms=0, vol_halflife_s=300.0, rebate_per_share=0.0

## Windows
- settled: 1524 (1520 on official resolution)
- total PnL $-24631.67; median window $-14.07; p10 $-123.34; p90 $+84.82
- windows positive: 41%; best 5% of windows = $+15189.22 of the total
- total without the best 5%: $-39820.89
- first half: 762 windows, total $-14057.65, median $-13.57
- second half: 762 windows, total $-10574.02, median $-15.78

| market | windows | total | median | positive |
|---|---|---|---|---|
| btc 15m | 95 | -1697.65 | -13.50 | 40% |
| btc 5m | 286 | -11962.21 | -54.28 | 30% |
| eth 15m | 95 | -189.63 | -4.72 | 47% |
| eth 5m | 286 | -3857.76 | -22.54 | 39% |
| sol 15m | 95 | -886.96 | -11.61 | 41% |
| sol 5m | 286 | -3935.09 | -11.19 | 40% |
| xrp 15m | 95 | -852.67 | -4.97 | 45% |
| xrp 5m | 286 | -1249.70 | +0.18 | 50% |

Binance-TWAP stand-in matches the official outcome in 1102/1132 windows.

## Fills
- 155642 fills, 1336290 shares
- markout 5 s per share: median -0.0085, p10 -0.1150, p90 +0.0750, against us 61%
- markout 30 s per share: median -0.0150, p10 -0.2250, p90 +0.1950, against us 57%
- markout 60 s per share: median -0.0150, p10 -0.2950, p90 +0.2850, against us 54%

By queue ahead when we joined (shares):

| bucket | fills | shares | median edge/sh | median 30 s markout/sh | $ at 30 s |
|---|---|---|---|---|---|
| 0 | 65606 | 543686 | +0.0253 | -0.0150 | -8390.78 |
| 1-500 | 59187 | 486482 | +0.0222 | -0.0150 | -5277.42 |
| 500-2000 | 24524 | 242213 | +0.0141 | -0.0150 | -3838.40 |
| > 2000 | 6325 | 63909 | +0.0118 | -0.0150 | -1009.64 |

By time to expiry (s):

| bucket | fills | shares | median edge/sh | median 30 s markout/sh | $ at 30 s |
|---|---|---|---|---|---|
| > 600 | 10430 | 89608 | +0.0289 | -0.0050 | -204.41 |
| 120-600 | 96357 | 817184 | +0.0208 | -0.0150 | -11824.32 |
| 30-120 | 46116 | 408122 | +0.0205 | -0.0350 | -6353.77 |
| < 30 | 2739 | 21376 | +0.0306 | -0.0601 | -133.74 |
```
