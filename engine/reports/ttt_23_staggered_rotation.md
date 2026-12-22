# ttt_23_staggered_rotation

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

## Tests (monthly return difference, % per month)

```
   item                                    test   d_is   t_is  d_oos  t_oos  d_all   t_all  nA  nB      p      q   pass
0    23   ETF staggered - mean single (monthly)  0.007  1.594  0.004  0.333  0.006   0.973  83 NaN  0.330  0.588  False
1    23  ETF staggered - worst single (monthly)  0.928  8.444  1.024  8.068  0.969  11.704  83 NaN  0.000  0.000   True
2    23         ETF staggered - day 1 (monthly) -0.074 -0.516  0.108  0.557  0.003   0.024  83 NaN  0.981  0.981  False
3    23   STK staggered - mean single (monthly) -0.027 -0.605 -0.016 -1.594 -0.023  -0.856  83 NaN  0.392  0.588  False
4    23  STK staggered - worst single (monthly)  2.175  2.979  1.175  8.160  1.753   4.096  83 NaN  0.000  0.000   True
5    23         STK staggered - day 1 (monthly) -0.045 -0.065 -0.309 -1.268 -0.156  -0.379  83 NaN  0.705  0.846  False
```

### ETF

CAGR % by anchor (timing sensitivity = range of single anchors):
```
                    IS   OOS
day 1            13.07  5.11
day 8            16.44  8.54
day 15           10.73  6.49
day 22            6.94  5.54
staggered 4x25%  11.89  6.54
```

| book (turnover x/yr) | CAGR % | vol % | Sharpe | Sortino | Omega | MaxDD % | Calmar | worst day % | worst month % | CVaR5 day % |
|---|---|---|---|---|---|---|---|---|---|---|
| day 1 IS | 13.1 | 23.1 | 0.65 | 0.92 | 1.13 | -31.4 | 0.42 | -11.7 | -9.4 | -3.29 |
| day 1 OOS | 5.1 | 15.4 | 0.40 | 0.54 | 1.08 | -20.1 | 0.25 | -7.4 | -5.9 | -2.34 |
| day 1: turnover 10.9x per year (one-way sum of weight changes) |
| day 8 IS | 16.4 | 23.4 | 0.77 | 1.09 | 1.15 | -34.9 | 0.47 | -11.7 | -11.1 | -3.38 |
| day 8 OOS | 8.5 | 15.0 | 0.62 | 0.87 | 1.12 | -18.4 | 0.47 | -5.8 | -6.6 | -2.25 |
| day 8: turnover 10.9x per year (one-way sum of weight changes) |
| day 15 IS | 10.7 | 23.3 | 0.56 | 0.77 | 1.11 | -36.6 | 0.29 | -12.9 | -15.7 | -3.40 |
| day 15 OOS | 6.5 | 15.4 | 0.48 | 0.65 | 1.09 | -20.5 | 0.32 | -7.4 | -6.6 | -2.38 |
| day 15: turnover 11.2x per year (one-way sum of weight changes) |
| day 22 IS | 6.9 | 23.7 | 0.40 | 0.56 | 1.08 | -36.2 | 0.19 | -13.0 | -13.0 | -3.45 |
| day 22 OOS | 5.5 | 15.5 | 0.42 | 0.58 | 1.08 | -19.5 | 0.28 | -7.4 | -8.8 | -2.39 |
| day 22: turnover 11.9x per year (one-way sum of weight changes) |
| staggered 4x25% IS | 11.9 | 23.1 | 0.60 | 0.84 | 1.12 | -34.8 | 0.34 | -12.3 | -11.9 | -3.36 |
| staggered 4x25% OOS | 6.5 | 14.9 | 0.50 | 0.68 | 1.10 | -19.6 | 0.33 | -6.9 | -6.2 | -2.27 |
| staggered 4x25%: turnover 11.2x per year (one-way sum of weight changes) |

### STK

CAGR % by anchor (timing sensitivity = range of single anchors):
```
                    IS    OOS
day 1            31.06  33.16
day 8            39.19  26.40
day 15           34.71  30.62
day 22           40.25  22.47
staggered 4x25%  36.41  27.94
```

| book (turnover x/yr) | CAGR % | vol % | Sharpe | Sortino | Omega | MaxDD % | Calmar | worst day % | worst month % | CVaR5 day % |
|---|---|---|---|---|---|---|---|---|---|---|
| day 1 IS | 31.1 | 45.3 | 0.82 | 1.23 | 1.19 | -41.6 | 0.75 | -22.9 | -32.7 | -5.93 |
| day 1 OOS | 33.2 | 39.0 | 0.93 | 1.30 | 1.18 | -40.5 | 0.82 | -11.7 | -22.6 | -6.10 |
| day 1: turnover 11.7x per year (one-way sum of weight changes) |
| day 8 IS | 39.2 | 44.4 | 0.96 | 1.44 | 1.22 | -40.2 | 0.98 | -21.9 | -32.4 | -5.93 |
| day 8 OOS | 26.4 | 39.5 | 0.79 | 1.10 | 1.15 | -46.0 | 0.57 | -12.0 | -24.5 | -6.28 |
| day 8: turnover 11.8x per year (one-way sum of weight changes) |
| day 15 IS | 34.7 | 39.2 | 0.96 | 1.38 | 1.19 | -38.9 | 0.89 | -14.9 | -18.8 | -5.53 |
| day 15 OOS | 30.6 | 39.8 | 0.87 | 1.21 | 1.17 | -47.0 | 0.65 | -11.7 | -25.0 | -6.27 |
| day 15: turnover 11.9x per year (one-way sum of weight changes) |
| day 22 IS | 40.3 | 35.3 | 1.14 | 1.62 | 1.22 | -38.8 | 1.04 | -14.4 | -17.9 | -5.09 |
| day 22 OOS | 22.5 | 39.6 | 0.71 | 0.99 | 1.14 | -46.3 | 0.49 | -11.0 | -25.8 | -6.29 |
| day 22: turnover 11.6x per year (one-way sum of weight changes) |
| staggered 4x25% IS | 36.4 | 40.6 | 0.97 | 1.41 | 1.20 | -39.4 | 0.92 | -18.1 | -24.1 | -5.62 |
| staggered 4x25% OOS | 27.9 | 39.3 | 0.83 | 1.14 | 1.16 | -45.1 | 0.62 | -11.3 | -24.5 | -6.21 |
| staggered 4x25%: turnover 11.7x per year (one-way sum of weight changes) |

