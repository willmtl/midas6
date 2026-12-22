# ttt_31_news_vs_price

Items 12, 13 and 31, earnings news versus price reaction (the only dated 'news' in the local data: core_newsitem is empty).
Events: EODHD earnings history for names in the PIT top 500 (2019+ members), live at the report, known timing only.
Surprise = EODHD surprise % (estimate as stored today, not verified point-in-time). Reaction window: BeforeMarket = close
before -> report-day close; AfterMarket = report-day close -> next close; reaction in excess of the EW universe.
Decision at the close ending the reaction window; entry at the NEXT close; forward excess vs EW.
12 bad-news immunity: misses (surprise < -2%) holding steady (reaction >= -1%) vs misses that fell (reaction <= -3%).
13 good-news rejection: beats (surprise > +2%) that fell (reaction <= -2%) vs beats that rose (reaction >= +2%), and the
   level of the rejected group. Primary 21 sessions for both.
31 expected vs observed: expected reaction = pooled OLS of reaction on surprise (clipped +-50%) fitted on events from
   earlier calendar months only (expanding); gap = reaction - expected, also scaled by the prior 60-session daily vol.
   Monthly quintiles of gap; Q5 - Q1 at 1/5/10/21/63 sessions. Categories: positive news + gain, negative + loss,
   neutral (|surprise| <= 2%) + large move (|reaction| > 5%) each vs all earnings events. Sector control not available
   (core_sector empty); market and volatility controlled via EW excess and the vol-scaled gap.

Expected-reaction slope (pct of reaction per pct of surprise), first/middle/last month: {'2019-05': 0.066, '2023-03': 0.063, '2026-12': 0.071}

Mean monthly x21 by gap quintile (IS | OOS):
```
q     1.0   2.0   3.0   4.0   5.0
IS   0.87 -0.05 -0.51 -0.33 -0.45
OOS -0.72 -0.28 -0.18 -0.64  0.29
```

Earnings events (2020+, full 63-session window): 12870. Groups: pos+gain 3355, neg+loss 1083, neutral+big up 205, neutral+big down 427

## Tests (excess %, monthly-clustered t)

```
    item                        test   d_is   t_is  d_oos  t_oos  d_all  t_all    nA       nB      p      q   pass
0     31                gap Q5-Q1 x1  0.326  2.064 -0.011 -0.092  0.193  1.803    76      NaN  0.071  0.664  False
1     31                gap Q5-Q1 x5 -0.442 -1.047  0.274  0.839 -0.160 -0.555    76      NaN  0.579  0.900  False
2     31               gap Q5-Q1 x10 -0.565 -1.102 -0.023 -0.057 -0.351 -1.010    76      NaN  0.312  0.729  False
3     31               gap Q5-Q1 x21 -1.325 -1.488  1.010  1.415 -0.403 -0.652    76      NaN  0.515  0.900  False
4     31               gap Q5-Q1 x63 -7.261 -1.529  0.804  0.600 -4.077 -1.384    76      NaN  0.166  0.664  False
5     31               gapz Q5-Q1 x1  0.451  2.899 -0.237 -1.629  0.179  1.541    76      NaN  0.123  0.664  False
6     31               gapz Q5-Q1 x5 -0.039 -0.125 -0.113 -0.459 -0.068 -0.323    76      NaN  0.747  0.931  False
7     31              gapz Q5-Q1 x10 -0.138 -0.324 -0.299 -0.852 -0.201 -0.693    76      NaN  0.489  0.900  False
8     31              gapz Q5-Q1 x21 -0.479 -0.669  0.580  0.883 -0.061 -0.121    76      NaN  0.904  0.931  False
9     31              gapz Q5-Q1 x63 -1.077 -1.087  2.010  1.108  0.141  0.150    76      NaN  0.881  0.931  False
10    31          pos+gain - all x21 -0.264 -0.995  0.318  0.480 -0.027 -0.086  3355  12870.0  0.931  0.931  False
11    31          neg+loss - all x21  0.072  0.067 -0.345 -0.448 -0.098 -0.139  1083  12870.0  0.889  0.931  False
12    31    neutral+big up - all x21 -2.902 -2.215  0.994  1.240 -0.987 -1.221   205  12870.0  0.222  0.664  False
13    31  neutral+big down - all x21 -0.520 -0.698 -0.633 -1.364 -0.566 -1.182   427  12870.0  0.237  0.664  False
```

## Tails of 21-session excess

```
                         n  mean   med     p5   p25   p75    p95    win  top5_share  mean_ex_top1
group                                                                                            
pos+gain IS           1942  0.17 -0.07 -13.15 -4.63  4.69  14.22  49.49      704.69         -0.24
pos+gain OOS          1413 -0.04 -0.47 -11.93 -4.94  4.11  13.17  46.64    -2586.81         -0.44
neg+loss IS            708 -0.10 -0.58 -16.47 -6.84  5.13  18.80  47.32    -1498.99         -0.65
neg+loss OOS           375 -0.73 -1.30 -13.26 -5.60  3.14  15.86  42.67     -150.06         -1.00
neutral+big up IS      100 -1.51 -1.39 -16.43 -5.69  2.37  11.88  41.00      -78.23         -1.94
neutral+big up OOS     105 -0.15 -1.25 -12.97 -4.47  2.94  14.38  43.81     -796.61         -0.51
neutral+big down IS    208  0.34 -0.50 -10.20 -4.55  4.15  14.35  47.60      328.53         -0.07
neutral+big down OOS   219 -1.09 -2.13 -13.06 -5.93  3.68  10.55  41.10      -68.62         -1.32
```

## Event books (21-session hold)

| book | CAGR % | vol % | Sharpe | Sortino | Omega | MaxDD % | Calmar | worst day % | worst month % | CVaR5 day % |
|---|---|---|---|---|---|---|---|---|---|---|
| pos+gain raw IS | 11.2 | 26.4 | 0.54 | 0.74 | 1.10 | -43.4 | 0.26 | -13.2 | -24.1 | -3.84 |
| pos+gain excess IS | -2.8 | 9.5 | -0.25 | -0.36 | 0.96 | -26.4 | -0.11 | -2.7 | -8.9 | -1.41 |
| pos+gain raw OOS | 12.9 | 15.8 | 0.84 | 1.26 | 1.16 | -12.9 | 1.00 | -4.5 | -8.3 | -2.16 |
| pos+gain excess OOS | -3.2 | 9.1 | -0.30 | -0.42 | 0.94 | -19.9 | -0.16 | -3.0 | -10.1 | -1.45 |
| pos+gain raw all | 11.9 | 22.5 | 0.61 | 0.86 | 1.12 | -43.4 | 0.28 | -13.2 | -24.1 | -3.25 |
| pos+gain excess all | -3.0 | 9.3 | -0.28 | -0.38 | 0.95 | -27.7 | -0.11 | -3.0 | -10.1 | -1.43 |
| pos+gain: invested days 97%, mean positions 41.6 |
| neg+loss raw IS | 0.6 | 38.7 | 0.21 | 0.31 | 1.04 | -53.9 | 0.01 | -15.7 | -22.4 | -5.37 |
| neg+loss excess IS | -10.6 | 23.8 | -0.35 | -0.56 | 0.93 | -53.2 | -0.20 | -6.8 | -14.4 | -3.29 |
| neg+loss raw OOS | 11.2 | 22.1 | 0.59 | 0.90 | 1.11 | -23.1 | 0.48 | -4.8 | -9.8 | -2.86 |
| neg+loss excess OOS | -4.4 | 15.8 | -0.20 | -0.30 | 0.96 | -30.8 | -0.14 | -4.6 | -6.6 | -2.21 |
| neg+loss raw all | 4.9 | 32.7 | 0.31 | 0.46 | 1.06 | -53.9 | 0.09 | -15.7 | -22.4 | -4.56 |
| neg+loss excess all | -8.0 | 20.8 | -0.30 | -0.46 | 0.94 | -63.7 | -0.13 | -6.8 | -14.4 | -2.89 |
| neg+loss: invested days 96%, mean positions 13.6 |
| neutral+big up raw IS | -17.1 | 25.1 | -0.62 | -0.82 | 0.86 | -62.7 | -0.27 | -10.8 | -26.0 | -4.35 |
| neutral+big up excess IS | -19.7 | 17.9 | -1.14 | -1.47 | 0.76 | -65.3 | -0.30 | -7.5 | -28.7 | -3.11 |
| neutral+big up raw OOS | 9.1 | 20.8 | 0.52 | 0.77 | 1.11 | -21.7 | 0.42 | -5.4 | -7.9 | -3.10 |
| neutral+big up excess OOS | -3.8 | 16.7 | -0.15 | -0.22 | 0.97 | -24.1 | -0.16 | -4.7 | -9.3 | -2.52 |
| neutral+big up raw all | -6.9 | 23.4 | -0.19 | -0.26 | 0.96 | -62.7 | -0.11 | -10.8 | -26.0 | -3.88 |
| neutral+big up excess all | -13.3 | 17.4 | -0.73 | -0.99 | 0.85 | -69.1 | -0.19 | -7.5 | -28.7 | -2.86 |
| neutral+big up: invested days 66%, mean positions 3.8 |
| neutral+big down raw IS | -1.6 | 31.3 | 0.10 | 0.16 | 1.02 | -41.7 | -0.04 | -10.4 | -16.4 | -4.39 |
| neutral+big down excess IS | -7.2 | 21.5 | -0.24 | -0.36 | 0.95 | -49.7 | -0.14 | -9.4 | -17.0 | -3.12 |
| neutral+big down raw OOS | 2.4 | 20.9 | 0.22 | 0.31 | 1.04 | -25.9 | 0.09 | -10.6 | -14.0 | -2.99 |
| neutral+big down excess OOS | -9.6 | 14.9 | -0.60 | -0.86 | 0.89 | -32.3 | -0.30 | -5.2 | -12.3 | -2.20 |
| neutral+big down raw all | 0.1 | 27.3 | 0.14 | 0.21 | 1.03 | -41.7 | 0.00 | -10.6 | -16.4 | -3.86 |
| neutral+big down excess all | -8.2 | 19.0 | -0.36 | -0.53 | 0.93 | -61.8 | -0.13 | -9.4 | -17.0 | -2.75 |
| neutral+big down: invested days 86%, mean positions 6.0 |
| EW universe IS | 14.2 | 26.1 | 0.64 | 0.90 | 1.13 | -42.0 | 0.34 | -13.0 | -20.7 | -3.80 |
| EW universe OOS | 15.9 | 15.0 | 1.06 | 1.56 | 1.21 | -17.4 | 0.91 | -5.7 | -5.8 | -2.09 |
| EW universe all | 14.9 | 22.0 | 0.74 | 1.05 | 1.15 | -42.0 | 0.36 | -13.0 | -20.7 | -3.20 |

