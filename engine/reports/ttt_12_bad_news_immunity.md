# ttt_12_bad_news_immunity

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

Earnings events (2020+, full 63-session window): 12870. Groups: miss steady 897, miss fell 912

## Tests (excess %, monthly-clustered t)

```
   item                          test   d_is   t_is  d_oos  t_oos  d_all  t_all   nA     nB      p      q   pass
0    12    miss steady - miss fell x5 -0.731 -0.845  0.181  0.363 -0.376 -0.668  897    912  0.504  0.677  False
1    12   miss steady - miss fell x21 -0.099 -0.102 -0.631 -0.565 -0.306 -0.417  897    912  0.677  0.677  False
2    12   miss steady - miss fell x63 -2.326 -1.013 -0.563 -0.320 -1.641 -1.054  897    912  0.292  0.677  False
3    12  miss steady - all events x21  0.111  0.123 -1.148 -1.249 -0.379 -0.578  897  12870  0.563  0.677  False
```

## Tails of 21-session excess

```
                   n  mean   med     p5   p25   p75    p95    win  top5_share  mean_ex_top1
group                                                                                      
miss steady IS   559  0.08 -0.64 -16.25 -5.75  4.66  19.90  46.87     2221.19         -0.46
miss steady OOS  338 -0.76 -1.04 -13.46 -5.29  3.65  13.30  44.38     -140.82         -1.05
miss fell IS     589 -0.30 -0.63 -16.98 -6.95  4.87  18.71  46.69     -532.54         -0.83
miss fell OOS    323 -0.68 -1.27 -14.30 -5.64  3.41  16.01  43.65     -164.96         -0.98
```

## Event books (21-session hold)

| book | CAGR % | vol % | Sharpe | Sortino | Omega | MaxDD % | Calmar | worst day % | worst month % | CVaR5 day % |
|---|---|---|---|---|---|---|---|---|---|---|
| miss steady raw IS | 1.6 | 37.4 | 0.23 | 0.33 | 1.05 | -52.3 | 0.03 | -18.6 | -20.2 | -5.48 |
| miss steady excess IS | -8.0 | 22.9 | -0.25 | -0.36 | 0.95 | -56.4 | -0.14 | -13.2 | -14.6 | -3.39 |
| miss steady raw OOS | -4.1 | 22.4 | -0.07 | -0.10 | 0.99 | -36.0 | -0.11 | -11.9 | -17.7 | -3.37 |
| miss steady excess OOS | -13.7 | 18.2 | -0.72 | -0.93 | 0.85 | -46.4 | -0.30 | -11.1 | -17.2 | -2.91 |
| miss steady raw all | -0.8 | 31.9 | 0.14 | 0.19 | 1.03 | -52.3 | -0.02 | -18.6 | -20.2 | -4.81 |
| miss steady excess all | -10.5 | 21.0 | -0.42 | -0.58 | 0.91 | -70.7 | -0.15 | -13.2 | -17.2 | -3.24 |
| miss steady: invested days 89%, mean positions 12.1 |
| miss fell raw IS | -1.6 | 41.1 | 0.16 | 0.24 | 1.03 | -59.2 | -0.03 | -15.8 | -23.5 | -5.80 |
| miss fell excess IS | -12.9 | 27.8 | -0.36 | -0.56 | 0.92 | -61.8 | -0.21 | -11.5 | -14.6 | -3.84 |
| miss fell raw OOS | 8.3 | 22.7 | 0.46 | 0.70 | 1.08 | -30.3 | 0.27 | -4.8 | -10.3 | -2.97 |
| miss fell excess OOS | -5.9 | 16.5 | -0.29 | -0.42 | 0.95 | -37.1 | -0.16 | -4.6 | -6.7 | -2.31 |
| miss fell raw all | 2.5 | 34.5 | 0.24 | 0.36 | 1.05 | -61.9 | 0.04 | -15.8 | -23.5 | -4.85 |
| miss fell excess all | -10.0 | 23.7 | -0.33 | -0.51 | 0.93 | -73.1 | -0.14 | -11.5 | -14.6 | -3.29 |
| miss fell: invested days 95%, mean positions 11.5 |
| EW universe IS | 14.2 | 26.1 | 0.64 | 0.90 | 1.13 | -42.0 | 0.34 | -13.0 | -20.7 | -3.80 |
| EW universe OOS | 15.9 | 15.0 | 1.06 | 1.56 | 1.21 | -17.4 | 0.91 | -5.7 | -5.8 | -2.09 |
| EW universe all | 14.9 | 22.0 | 0.74 | 1.05 | 1.15 | -42.0 | 0.36 | -13.0 | -20.7 | -3.20 |

