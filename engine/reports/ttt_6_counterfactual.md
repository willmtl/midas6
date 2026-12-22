# ttt_6_counterfactual

Item 6, counterfactual portfolio simulator on the flagship rotation book (engine/.cache/studies/flagship_history.json,
monthly picks 2016-08..2026-11: ticker, sector ETF, relative weight normalized to the exposure; cash at 0%). Prices = DB closes (price
only, no dividends; a delisted pick is held at its last close, i.e. becomes cash). One pot of capital, no overlap, no
leverage: a book is bought at one close and sold at the close where the next book is bought.
Variants (each a full daily book, same weights):
  base     = buy at close(formation date), sell at close(next formation date)
  delay1   = whole schedule one session late (buy formation+1, sell next formation+1; sell funds the next buy)
  hold+5   = old book held 5 extra sessions; with one pot the next book can only be bought when that cash is freed, so
             the schedule shifts 5 sessions (= delay5). Diagnostic: old picks minus new picks over those 5 sessions.
  etf      = each pick replaced by its own sector ETF ("the underlying")
  spy      = SPY at the same exposure (benchmark substitute)
Tests: monthly paired differences (variant - base), IS 2020-23 / OOS 2024+, BH over the set. Last full month Nov 2026.
Not covered: cash/collateral of the options wheel (needs live fill logs and 15:50 chains).

Per-pick check vs stored returns: n 573, corr 0.976, median |diff| 0.34 pp, |diff|>5pp 8.4% (stored returns include dividends / delisting values; DB closes are price only). Monthly book check vs stored basket_ret: n 123, corr 0.980, mean stored 4.52% vs DB 4.64% per month.

## Tests (variant - base, % per month)

```
   item                                           test   d_is   t_is  d_oos  t_oos  d_all  t_all   nA  nB      p      q   pass
0     6                      delay1 - base (monthly %)  0.024  0.058 -1.105 -1.945 -0.452 -1.308   83 NaN  0.191  0.239  False
1     6           hold+5 (= delay5) - base (monthly %)  0.155  0.184 -1.583 -1.245 -0.578 -0.795   83 NaN  0.426  0.426  False
2     6              etf substitute - base (monthly %) -2.789 -1.957 -5.015 -3.196 -3.728 -3.524   83 NaN  0.000  0.001  False
3     6              spy substitute - base (monthly %) -3.237 -2.061 -5.759 -3.089 -4.301 -3.579   83 NaN  0.000  0.001   True
4     6  old-new picks, 5 sessions after rebalance (%) -0.405 -0.661 -1.369 -1.339 -0.689 -1.311  122 NaN  0.190  0.239  False
```

## Books (daily, 2020+)

| book | CAGR % | vol % | Sharpe | Sortino | Omega | MaxDD % | Calmar | worst day % | worst month % | CVaR5 day % |
|---|---|---|---|---|---|---|---|---|---|---|
| base IS | 51.3 | 48.3 | 1.10 | 1.71 | 1.22 | -48.0 | 1.07 | -11.5 | -18.9 | -6.49 |
| base OOS | 109.5 | 48.1 | 1.78 | 3.00 | 1.40 | -40.0 | 2.74 | -17.9 | -24.0 | -5.84 |
| delay1 IS | 51.7 | 48.1 | 1.11 | 1.73 | 1.22 | -42.9 | 1.21 | -11.5 | -20.3 | -6.42 |
| delay1 OOS | 84.0 | 48.0 | 1.51 | 2.53 | 1.33 | -42.6 | 1.97 | -17.9 | -25.7 | -5.80 |
| hold+5 (= delay5) IS | 55.0 | 47.8 | 1.15 | 1.82 | 1.23 | -56.6 | 0.97 | -11.6 | -28.4 | -6.25 |
| hold+5 (= delay5) OOS | 72.6 | 47.1 | 1.39 | 2.25 | 1.30 | -44.5 | 1.63 | -17.9 | -24.8 | -5.89 |
| etf substitute IS | 15.5 | 29.2 | 0.64 | 0.90 | 1.12 | -35.7 | 0.43 | -11.1 | -16.3 | -4.26 |
| etf substitute OOS | 25.4 | 29.5 | 0.92 | 1.24 | 1.19 | -28.3 | 0.90 | -24.1 | -13.5 | -4.02 |
| spy substitute IS | 11.2 | 22.4 | 0.59 | 0.82 | 1.12 | -33.7 | 0.33 | -10.9 | -12.5 | -3.41 |
| spy substitute OOS | 17.0 | 15.9 | 1.07 | 1.57 | 1.23 | -18.8 | 0.91 | -5.9 | -5.6 | -2.30 |

## Tails of the paired differences

```
                               n  mean   med     p5    p25   p75    p95    win  top5_share  mean_ex_top1
group                                                                                                   
delay1 - base IS              48  0.02  0.16  -5.29  -1.15  1.68   4.40  58.33     1026.89         -0.12
delay1 - base OOS             35 -1.10 -1.40  -6.11  -2.44  0.38   3.99  34.29      -20.82         -1.37
hold+5 (= delay5) - base IS   48  0.16  0.01  -9.09  -2.89  3.01   9.48  50.00      345.47         -0.18
hold+5 (= delay5) - base OOS  35 -1.58 -1.69 -13.77  -5.37  0.93  10.78  40.00      -41.32         -2.30
etf substitute - base IS      48 -2.79 -0.61 -16.19  -8.33  3.54   8.79  43.75      -23.47         -3.31
etf substitute - base OOS     35 -5.02 -4.68 -22.10  -8.54  1.22   5.51  31.43       -8.05         -5.58
spy substitute - base IS      48 -3.24 -2.04 -21.45 -10.40  2.83  11.47  37.50      -20.85         -3.72
spy substitute - base OOS     35 -5.76 -5.91 -22.97 -12.44 -0.65  13.25  20.00      -10.39         -6.54
old-new 5d IS                 86 -0.40 -0.32 -10.35  -3.26  2.59   9.07  46.51     -130.01         -0.58
old-new 5d OOS                36 -1.37 -0.78 -10.24  -5.08  1.08  10.34  38.89      -34.87         -1.90
```

Base minus SPY substitute, % per month: mean 4.30; without the best 3 months 3.32; best 3 2020-04: +31.8, 2026-06: +30.6, 2020-07: +29.0.

