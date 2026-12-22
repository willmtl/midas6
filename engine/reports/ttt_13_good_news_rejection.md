# ttt_13_good_news_rejection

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

Earnings events (2020+, full 63-session window): 12870. Groups: beat fell 2306, beat rose 3355

## Tests (excess %, monthly-clustered t)

```
   item                       test   d_is   t_is  d_oos  t_oos  d_all  t_all    nA      nB      p      q   pass
0    13   beat fell - beat rose x5  0.513  1.360  0.037  0.079  0.319  1.093  2306  3355.0  0.274  0.317  False
1    13  beat fell - beat rose x21  1.181  2.025 -0.176 -0.230  0.628  1.340  2306  3355.0  0.180  0.270  False
2    13  beat fell - beat rose x63  4.834  1.524  2.202  1.395  3.762  1.898  2306  3355.0  0.058  0.270  False
3    13         beat fell level x5  0.472  1.644 -0.218 -1.122  0.191  1.000  2306     NaN  0.317  0.317  False
4    13        beat fell level x21  0.808  1.636 -0.001 -0.002  0.479  1.453  2306     NaN  0.146  0.270  False
5    13        beat fell level x63  3.641  1.175  1.223  1.053  2.656  1.403  2306     NaN  0.160  0.270  False
```

## Tails of 21-session excess

```
                  n  mean   med     p5   p25   p75    p95    win  top5_share  mean_ex_top1
group                                                                                     
beat fell IS   1308  0.60 -0.36 -13.56 -5.09  4.73  17.02  48.01      262.67          0.01
beat fell OOS   998  0.18 -0.41 -12.26 -4.92  4.90  14.04  48.00      604.75         -0.14
beat rose IS   1942  0.17 -0.07 -13.15 -4.63  4.69  14.22  49.49      704.69         -0.24
beat rose OOS  1413 -0.04 -0.47 -11.93 -4.94  4.11  13.17  46.64    -2586.81         -0.44
```

## Event books (21-session hold)

| book | CAGR % | vol % | Sharpe | Sortino | Omega | MaxDD % | Calmar | worst day % | worst month % | CVaR5 day % |
|---|---|---|---|---|---|---|---|---|---|---|
| beat fell raw IS | 18.8 | 29.3 | 0.74 | 1.07 | 1.15 | -41.6 | 0.45 | -12.2 | -22.3 | -4.15 |
| beat fell excess IS | 4.4 | 13.0 | 0.40 | 0.63 | 1.08 | -15.6 | 0.28 | -3.9 | -5.8 | -1.75 |
| beat fell raw OOS | 22.6 | 20.0 | 1.12 | 1.69 | 1.24 | -24.8 | 0.91 | -10.7 | -6.4 | -2.65 |
| beat fell excess OOS | 5.6 | 10.9 | 0.55 | 0.82 | 1.11 | -9.7 | 0.58 | -5.2 | -5.6 | -1.56 |
| beat fell raw all | 20.4 | 25.7 | 0.85 | 1.25 | 1.18 | -41.6 | 0.49 | -12.2 | -22.3 | -3.59 |
| beat fell excess all | 4.9 | 12.2 | 0.46 | 0.70 | 1.10 | -15.6 | 0.32 | -5.2 | -5.8 | -1.68 |
| beat fell: invested days 97%, mean positions 28.7 |
| beat rose raw IS | 11.2 | 26.4 | 0.54 | 0.74 | 1.10 | -43.4 | 0.26 | -13.2 | -24.1 | -3.84 |
| beat rose excess IS | -2.8 | 9.5 | -0.25 | -0.36 | 0.96 | -26.4 | -0.11 | -2.7 | -8.9 | -1.41 |
| beat rose raw OOS | 12.9 | 15.8 | 0.84 | 1.26 | 1.16 | -12.9 | 1.00 | -4.5 | -8.3 | -2.16 |
| beat rose excess OOS | -3.2 | 9.1 | -0.30 | -0.42 | 0.94 | -19.9 | -0.16 | -3.0 | -10.1 | -1.45 |
| beat rose raw all | 11.9 | 22.5 | 0.61 | 0.86 | 1.12 | -43.4 | 0.28 | -13.2 | -24.1 | -3.25 |
| beat rose excess all | -3.0 | 9.3 | -0.28 | -0.38 | 0.95 | -27.7 | -0.11 | -3.0 | -10.1 | -1.43 |
| beat rose: invested days 97%, mean positions 41.6 |
| EW universe IS | 14.2 | 26.1 | 0.64 | 0.90 | 1.13 | -42.0 | 0.34 | -13.0 | -20.7 | -3.80 |
| EW universe OOS | 15.9 | 15.0 | 1.06 | 1.56 | 1.21 | -17.4 | 0.91 | -5.7 | -5.8 | -2.09 |
| EW universe all | 14.9 | 22.0 | 0.74 | 1.05 | 1.15 | -42.0 | 0.36 | -13.0 | -20.7 | -3.20 |

