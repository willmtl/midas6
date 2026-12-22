# ttt_24_ranking_confidence

Items 23 (staggered rotation) and 24 (ranking confidence / incumbent hysteresis). The live accel-sector value engine
(rebalance_timing_study.py) cannot run in this checkout (config.py and sector_holdings.py are empty), so two fixed,
pre-declared rotation books stand in:
  ETF: 11 SPDR sector ETFs (DB closes, price only, XLC from 2018), score = 126-session return, hold top 3 equal weight.
  STK: PIT top 500 (delisted kept), score = 12-1 momentum, hold top 20 equal weight.
Monthly rebalance; signal at the close of the anchor session (first session on/after day 1, 8, 15 or 22 of the month),
traded at the next close; holdings drift between rebalances; 5 bp a side (ETF) / 10 bp (STK) on traded notional.
23: single-anchor books (each anchor) vs a staggered book (four independent quarter tranches, one per anchor).
    Timing sensitivity = spread of results across single anchors. Test: monthly return of staggered minus the mean of
    the single-anchor books (the expected value of picking one date at random) and minus the best/worst anchor.
24: on the day-1 anchor, incumbents are kept unless a challenger clears a margin: ETF score margin 0/2/5/10 points of
    126-session return; STK rank buffer (keep while ranked within top 20+b), b = 0/10/20/40. Turnover saved vs return.
IS 2020-2023, OOS 2024+; last full month Nov 2026.

## Tests (monthly return difference vs no margin, % per month)

```
   item                                test   d_is   t_is  d_oos  t_oos  d_all  t_all  nA  nB      p      q   pass
0    24   ETF margin 2 - margin 0 (monthly)  0.108  0.817  0.014  0.115  0.069  0.741  83 NaN  0.458  0.852  False
1    24   ETF margin 5 - margin 0 (monthly) -0.056 -0.304  0.264  0.745  0.079  0.431  83 NaN  0.666  0.852  False
2    24  ETF margin 10 - margin 0 (monthly) -0.286 -1.013  0.536  1.571  0.061  0.275  83 NaN  0.783  0.852  False
3    24  STK buffer 10 - buffer 0 (monthly)  0.039  0.199 -0.135 -0.511 -0.034 -0.214  83 NaN  0.831  0.852  False
4    24  STK buffer 20 - buffer 0 (monthly)  0.140  0.607 -0.288 -0.698 -0.041 -0.186  83 NaN  0.852  0.852  False
5    24  STK buffer 40 - buffer 0 (monthly)  0.085  0.330  0.177  0.448  0.123  0.557  83 NaN  0.577  0.852  False
```

### ETF

| book (turnover x/yr) | CAGR % | vol % | Sharpe | Sortino | Omega | MaxDD % | Calmar | worst day % | worst month % | CVaR5 day % |
|---|---|---|---|---|---|---|---|---|---|---|
| margin 0 IS | 13.1 | 23.1 | 0.65 | 0.92 | 1.13 | -31.4 | 0.42 | -11.7 | -9.4 | -3.29 |
| margin 0 OOS | 5.1 | 15.4 | 0.40 | 0.54 | 1.08 | -20.1 | 0.25 | -7.4 | -5.9 | -2.34 |
| margin 0: turnover 10.9x per year (one-way sum of weight changes) |
| margin 2 IS | 14.2 | 23.6 | 0.68 | 0.96 | 1.13 | -34.0 | 0.42 | -12.4 | -11.2 | -3.42 |
| margin 2 OOS | 5.3 | 15.4 | 0.41 | 0.55 | 1.08 | -20.5 | 0.26 | -7.4 | -5.9 | -2.36 |
| margin 2: turnover 7.4x per year (one-way sum of weight changes) |
| margin 5 IS | 12.1 | 23.5 | 0.61 | 0.85 | 1.12 | -32.9 | 0.37 | -11.4 | -11.7 | -3.40 |
| margin 5 OOS | 8.3 | 15.7 | 0.59 | 0.80 | 1.12 | -20.1 | 0.42 | -7.4 | -6.9 | -2.40 |
| margin 5: turnover 5.1x per year (one-way sum of weight changes) |
| margin 10 IS | 9.3 | 23.2 | 0.50 | 0.69 | 1.10 | -33.0 | 0.28 | -11.3 | -10.2 | -3.39 |
| margin 10 OOS | 12.0 | 15.8 | 0.80 | 1.14 | 1.16 | -18.3 | 0.66 | -5.8 | -6.9 | -2.34 |
| margin 10: turnover 3.5x per year (one-way sum of weight changes) |

### STK

| book (turnover x/yr) | CAGR % | vol % | Sharpe | Sortino | Omega | MaxDD % | Calmar | worst day % | worst month % | CVaR5 day % |
|---|---|---|---|---|---|---|---|---|---|---|
| buffer 0 IS | 31.1 | 45.3 | 0.82 | 1.23 | 1.19 | -41.6 | 0.75 | -22.9 | -32.7 | -5.93 |
| buffer 0 OOS | 33.2 | 39.0 | 0.93 | 1.30 | 1.18 | -40.5 | 0.82 | -11.7 | -22.6 | -6.10 |
| buffer 0: turnover 11.7x per year (one-way sum of weight changes) |
| buffer 10 IS | 32.1 | 45.7 | 0.83 | 1.26 | 1.19 | -42.6 | 0.75 | -23.1 | -32.8 | -5.91 |
| buffer 10 OOS | 31.1 | 39.3 | 0.89 | 1.23 | 1.17 | -43.9 | 0.71 | -11.4 | -22.6 | -6.13 |
| buffer 10: turnover 8.5x per year (one-way sum of weight changes) |
| buffer 20 IS | 33.0 | 45.4 | 0.85 | 1.29 | 1.19 | -42.3 | 0.78 | -22.9 | -32.7 | -5.86 |
| buffer 20 OOS | 29.0 | 39.7 | 0.84 | 1.16 | 1.16 | -44.0 | 0.66 | -12.8 | -20.3 | -6.21 |
| buffer 20: turnover 7.4x per year (one-way sum of weight changes) |
| buffer 40 IS | 32.4 | 45.5 | 0.84 | 1.28 | 1.19 | -42.5 | 0.76 | -23.1 | -33.5 | -5.83 |
| buffer 40 OOS | 36.5 | 38.9 | 0.99 | 1.39 | 1.20 | -41.6 | 0.88 | -12.3 | -19.2 | -6.03 |
| buffer 40: turnover 6.6x per year (one-way sum of weight changes) |

