# ttt_68_post_earnings_vol

Item 68, post-earnings volatility forecast recovery (stock level; the implied-vol part needs chains). For EODHD earnings
events (PIT top 500, live, known stamp, 2020+), compare volatility estimates that include the reaction day with the same
estimate with the reaction-day return removed, k sessions after the event: close-to-close 20- and 60-session realized vol
and an EWMA (lambda 0.94, RiskMetrics). Distortion = with / without - 1 (median and p90 across events) by k. Also the
accuracy question: does the jump-inflated estimate over-forecast the next 20 sessions' realized vol (ratio forecast /
realized, with vs without the jump).

Events 5964 (random sample of up to 6000).

## Distortion of the estimate k sessions after the reaction day (with jump / without - 1)

```
    rv20 med %  rv60 med %  ewma med %  rv20 p90 %  rv60 p90 %  ewma p90 %
k                                                                         
0          3.0         0.8         9.6        57.7        20.1        70.0
1          2.8         0.8         8.6        55.3        19.8        63.2
5          2.7         0.8         6.6        52.5        19.7        49.9
10         2.6         0.8         5.0        52.1        19.7        38.7
15         2.6         0.8         3.7        54.0        19.7        30.7
19         2.7         0.8         2.9        53.7        19.5        24.9
20         0.0         0.8         2.7         0.0        19.6        23.5
21         0.0         0.8         2.5         0.0        19.4        21.9
30         0.0         0.7         1.4         0.0        19.6        13.2
40         0.0         0.7         0.8         0.0        19.5         7.3
59         0.0         0.8         0.2         0.0        19.4         2.2
60         0.0         0.0         0.2         0.0         0.0         2.1
61         0.0         0.0         0.2         0.0         0.0         1.9
```

## Forecast of next-20-session realized vol at the reaction close (ratio forecast / realized)

20-session vol including the jump: median 1.15, p90 1.91; excluding it: median 0.98, p90 1.56.

