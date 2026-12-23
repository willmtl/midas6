# split_drift: post-split drift (video KayNeFqZoAo)

Claim (the video): across 1,968 US forward splits from 2000 to 2025, the classic post-split drift (Ikenberry et al. 1996, about +8% excess in year 1) has disappeared.

Test:
- Cache only: Polygon splits × cached daily bars.
- 475 forward splits with ratio >= 1.5, ex-date 2000+, price >= $5. They cover 361 tickers, only those with both caches, so this is a subset.
- Entry at the ex-date close. Excess vs SPY.
- Baseline: the same tickers' month-end entries, so survivorship and the pool affect both alike.

Numbers: `split_drift.txt`.

| 250d excess vs SPY, mean | 00-13 | 14-19 | 20-23 | 24+ | all |
|---|---|---|---|---|---|
| splits | +5.17 (n 185) | -5.72 (n 90) | -9.61 (n 90) | -9.86 (n 110) | -2.62 |
| baseline (same tickers, month-ends) | +6.55 | -3.66 | -8.67 | -2.88 | -3.27 |

- Shorter horizons agree. All splits: 20d -0.66 vs -0.41, 60d -0.52 vs -1.08. Every t is within ±1.5.
- Without the top 10 events, the 250-day mean drops from -2.62% to -5.18%.

**Verdict:** the video is confirmed. There is no post-split drift since 2000 in our data. Since 2014, splitting stocks trail their own pool at 250 days. No trade.
