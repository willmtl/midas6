# ttt_35_earnings_quality

Item 35, earnings quality deterioration. Month-end sampling 2020+, live PIT top 500, latest report with avail_date <=
month-end (period_end + 45 days). Flag = trailing-4-quarter net income up year over year (same fiscal quarters) while TTM
operating cash flow is down year over year. Sub-flag: inventory growing faster than revenue YoY (receivables and payables
are not in core_financialreport, so the working-capital split is inventory only). Value book (proxy; the live value book's
sector-ETF engine is not runnable here) = top quintile of TTM earnings yield (TTM net income / close x shares). Compare the
book unchanged, with the flag as a veto, and with an accrual veto (top quintile of (TTM NI - TTM OCF) / total assets).
Primary 63-session excess vs EW, entry next close; monthly observations (63-session windows overlap).

Name-months 38818; flagged 17.8%; value book 7799 name-months, flagged within it 23.3%.

## Tests

```
   item                                                             test   d_is   t_is  d_oos  t_oos  d_all  t_all    nA     nB      p      q   pass
0    35                                 universe flagged - unflagged x21 -0.334 -1.429 -0.430 -2.123 -0.372 -2.310  6924  31894  0.021  0.052  False
1    35                                 universe flagged - unflagged x63 -1.207 -3.280 -0.901 -2.470 -1.085 -4.114  6924  31894  0.000  0.000   True
2    35                              value flagged - value unflagged x63 -0.805 -1.493 -0.439 -0.653 -0.659 -1.574  1816   5983  0.116  0.144  False
3    35                             value flag+inventory - unflagged x63 -0.484 -0.359 -0.772 -0.400 -0.599 -0.539   433   5983  0.590  0.590  False
4    35                                 value: flag veto - unchanged x63  0.236  1.800  0.140  0.861  0.198  1.945  5983   7799  0.052  0.088  False
5    35                              value: flag veto - accrual veto x63  0.495  1.624 -0.273 -0.902  0.188  0.845  5983   4950  0.398  0.442  False
6    35                              universe flagged - high accrual x63 -0.213 -0.613 -0.828 -1.751 -0.459 -1.629  6924   7803  0.103  0.144  False
7    35  non-overlap (months = 1 mod 3) universe flagged - unflagged x63 -1.267 -1.625 -0.641 -1.025 -1.012 -1.938  2352  10763  0.053  0.088  False
8    35  non-overlap (months = 2 mod 3) universe flagged - unflagged x63 -1.012 -1.573 -1.521 -2.555 -1.220 -2.730  2327  10772  0.006  0.032  False
9    35  non-overlap (months = 3 mod 3) universe flagged - unflagged x63 -1.341 -2.704 -0.505 -0.726 -1.020 -2.515  2245  10359  0.012  0.040  False
```

## Vetoed value names (63-session excess): avoided losses vs missed winners

```
     vetoed  avoided_below_m20  missed_above_p20  mean_x63  median_x63
IS   1050.0              110.0              85.0     -1.37       -2.30
OOS   766.0               80.0              71.0     -0.30       -0.25
```

## Tails of 63-session excess

```
                            n  mean   med     p5    p25   p75    p95    win  top5_share  mean_ex_top1
group                                                                                                
value unchanged IS       4689 -0.64 -1.33 -27.29 -10.98  9.00  27.21  46.73     -329.60         -1.35
value unchanged OOS      3110 -0.10 -1.00 -23.93  -9.61  8.10  26.33  47.27    -2098.67         -0.73
value, flag veto IS      3639 -0.43 -1.11 -27.89 -10.92  9.23  27.75  47.43     -508.14         -1.19
value, flag veto OOS     2344 -0.03 -1.11 -22.67  -9.55  7.78  25.89  46.63    -7119.51         -0.64
value, accrual veto IS   2885 -0.95 -1.88 -27.93 -11.36  8.67  27.57  45.27     -234.38         -1.70
value, accrual veto OOS  2065  0.34 -0.91 -23.61 -10.20  8.55  29.30  47.26      651.73         -0.33
```

## Books (monthly, 63-session hold, about three overlapping tranches)

| book | CAGR % | vol % | Sharpe | Sortino | Omega | MaxDD % | Calmar | worst day % | worst month % | CVaR5 day % |
|---|---|---|---|---|---|---|---|---|---|---|
| value unchanged raw IS | 11.5 | 31.1 | 0.51 | 0.71 | 1.10 | -50.7 | 0.23 | -14.5 | -29.5 | -4.53 |
| value unchanged excess IS | -1.8 | 8.7 | -0.16 | -0.23 | 0.97 | -15.7 | -0.11 | -2.8 | -9.9 | -1.23 |
| value unchanged raw OOS | 16.6 | 16.3 | 1.02 | 1.51 | 1.20 | -20.2 | 0.82 | -6.4 | -6.9 | -2.21 |
| value unchanged excess OOS | -0.5 | 6.3 | -0.05 | -0.08 | 0.99 | -10.2 | -0.05 | -1.3 | -3.1 | -0.85 |
| value unchanged raw all | 13.7 | 25.9 | 0.62 | 0.88 | 1.13 | -50.7 | 0.27 | -14.5 | -29.5 | -3.77 |
| value unchanged excess all | -1.3 | 7.8 | -0.12 | -0.18 | 0.98 | -16.2 | -0.08 | -2.8 | -9.9 | -1.08 |
| value unchanged: invested days 98%, mean positions 286.3 |
| value, flag veto raw IS | 12.7 | 31.4 | 0.54 | 0.76 | 1.11 | -51.2 | 0.25 | -14.0 | -30.2 | -4.59 |
| value, flag veto excess IS | -0.8 | 9.4 | -0.03 | -0.05 | 0.99 | -16.7 | -0.05 | -3.2 | -10.8 | -1.34 |
| value, flag veto raw OOS | 17.3 | 16.6 | 1.04 | 1.53 | 1.20 | -20.3 | 0.85 | -6.7 | -7.4 | -2.25 |
| value, flag veto excess OOS | 0.1 | 6.8 | 0.05 | 0.07 | 1.01 | -10.9 | 0.01 | -1.6 | -3.5 | -0.92 |
| value, flag veto raw all | 14.6 | 26.2 | 0.65 | 0.93 | 1.14 | -51.2 | 0.29 | -14.0 | -30.2 | -3.80 |
| value, flag veto excess all | -0.4 | 8.4 | -0.01 | -0.01 | 1.00 | -16.7 | -0.02 | -3.2 | -10.8 | -1.18 |
| value, flag veto: invested days 98%, mean positions 219.7 |
| value, accrual veto raw IS | 10.2 | 31.9 | 0.46 | 0.65 | 1.09 | -52.4 | 0.19 | -14.6 | -31.9 | -4.70 |
| value, accrual veto excess IS | -2.9 | 10.5 | -0.23 | -0.33 | 0.96 | -19.0 | -0.15 | -3.7 | -12.9 | -1.51 |
| value, accrual veto raw OOS | 18.9 | 16.6 | 1.13 | 1.66 | 1.23 | -20.5 | 0.92 | -6.6 | -6.1 | -2.27 |
| value, accrual veto excess OOS | 1.4 | 7.7 | 0.21 | 0.30 | 1.04 | -11.3 | 0.12 | -1.8 | -3.8 | -1.08 |
| value, accrual veto raw all | 13.8 | 26.5 | 0.62 | 0.88 | 1.13 | -52.4 | 0.26 | -14.6 | -31.9 | -3.89 |
| value, accrual veto excess all | -1.1 | 9.4 | -0.07 | -0.10 | 0.99 | -21.1 | -0.05 | -3.7 | -12.9 | -1.34 |
| value, accrual veto: invested days 98%, mean positions 181.7 |
| EW universe IS | 14.2 | 26.1 | 0.64 | 0.90 | 1.13 | -42.0 | 0.34 | -13.0 | -20.7 | -3.80 |
| EW universe OOS | 15.9 | 15.0 | 1.06 | 1.56 | 1.21 | -17.4 | 0.91 | -5.7 | -5.8 | -2.09 |
| EW universe all | 14.9 | 22.0 | 0.74 | 1.05 | 1.15 | -42.0 | 0.36 | -13.0 | -20.7 | -3.20 |

