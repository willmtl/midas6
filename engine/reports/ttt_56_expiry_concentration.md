# ttt_56_expiry_concentration

Item 56, clustered vs staggered expirations at about the same initial option risk (QQQ, 16:15 EOD chains 2020-2026).
Cash-secured short 0.20-delta puts sized on equity (fractional shares, delta x notional the same at every entry), sold at the
bid (spread <= 10% of mid + 0.05), $0.65 a contract, held to expiry and settled at intrinsic (assignment = cash), re-sold the
next session. Tenor k weeks (expiry closest to 7k DTE, within 7k-3..7k+5):
  clustered-k: the whole book in one put, every k weeks; staggered-k: k sub-books of 1/k each, sub-book j's first put has
  tenor j+1 weeks, then k weeks, so about 1/k of the book expires each week. k = 1 is the weekly wheel put (both the same).
Clustered-k vs staggered-k isolates the staggering from the tenor. Daily marks at the 16:15 mid (last mark if unquoted).
Cash demand = assignment notional (n x K on puts expiring ITM) per expiry date, % of book equity. Weekly book returns:
tails, mean without the top 5 weeks, IS 2020-23 / OOS 2024+; paired weekly difference staggered - clustered, week-clustered t.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_56_expiry_concentration.py
shortcut: no wheel calls (assignment is cash-settled at intrinsic, as a put-only book); cash earns 0; no early exercise.

| book | CAGR | Sharpe | Omega | MaxDD | weekly q10 | q50 | q90 | mean | mean ex top 5 wk | IS Sharpe/Omega | OOS Sharpe/Omega | assign dates/yr | demand q90 | demand max | worst week |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| clustered-1w | 5.00 | 0.56 | 1.18 | -16.66 | -0.90 | 0.31 | 0.68 | 0.099 | 0.070 | 0.53/1.18 | 0.62/1.19 | 8.3 | 102.8% | 111.4% | -7.79 |
| clustered-2w | 8.93 | 1.04 | 1.35 | -14.73 | -0.46 | 0.23 | 0.81 | 0.169 | 0.121 | 1.07/1.35 | 1.01/1.34 | 3.4 | 103.3% | 111.1% | -9.09 |
| staggered-2w | 6.86 | 0.83 | 1.25 | -13.61 | -0.47 | 0.22 | 0.76 | 0.132 | 0.093 | 0.82/1.25 | 0.85/1.26 | 6.7 | 53.1% | 54.6% | -7.49 |
| clustered-3w | 9.13 | 0.97 | 1.34 | -16.00 | -0.42 | 0.14 | 0.79 | 0.174 | 0.107 | 0.92/1.32 | 1.10/1.39 | 2.0 | 105.4% | 106.5% | -7.38 |
| staggered-3w | 6.42 | 0.75 | 1.24 | -15.10 | -0.46 | 0.19 | 0.73 | 0.124 | 0.080 | 0.78/1.24 | 0.72/1.23 | 6.6 | 36.0% | 39.3% | -6.42 |
| clustered-4w | 5.47 | 0.60 | 1.20 | -12.22 | -0.53 | 0.10 | 0.75 | 0.109 | 0.033 | 0.78/1.25 | 0.36/1.12 | 1.7 | 105.6% | 109.8% | -6.45 |
| staggered-4w | 5.46 | 0.67 | 1.20 | -13.35 | -0.56 | 0.17 | 0.71 | 0.107 | 0.059 | 0.70/1.20 | 0.64/1.20 | 6.6 | 29.0% | 31.2% | -6.16 |

k=2: in the clustered book's worst 5% weeks (19), clustered mean -2.51%, staggered -2.34%; weekly return corr 0.91
k=3: in the clustered book's worst 5% weeks (19), clustered mean -2.68%, staggered -2.42%; weekly return corr 0.89
k=4: in the clustered book's worst 5% weeks (19), clustered mean -2.72%, staggered -2.28%; weekly return corr 0.88

## Paired tests (weekly, IS / OOS; BH across the item)

```
                                                   test       m_is     t_is      m_oos   t_oos      m_all    t_all  n_all      q  pass
              staggered-2w - clustered-2w weekly return -0.0003841   -1.362   -0.00036  -1.066 -0.0003738   -1.728    364  0.252 False
staggered-2w - clustered-2w weekly |return| (smoother?)   -2.7e-05 -0.09887 -0.0001324 -0.4008 -7.218e-05   -0.343    364 0.9033 False
              staggered-3w - clustered-3w weekly return -0.0004705    -1.15 -0.0005348  -2.047  -0.000498   -1.924    364  0.252 False
staggered-3w - clustered-3w weekly |return| (smoother?) -0.0006343    -1.58  3.166e-05   0.122 -0.0003489   -1.367    364 0.3435 False
              staggered-4w - clustered-4w weekly return -0.0002626  -0.6242  0.0003047  0.8599 -1.943e-05 -0.06833    364 0.9455 False
staggered-4w - clustered-4w weekly |return| (smoother?)  0.0001599   0.3863 -0.0004194  -1.191 -8.839e-05   -0.315    364 0.9033 False
```

**Verdict:** no test passes (same sign, |t|>2 both halves, q<0.10).

