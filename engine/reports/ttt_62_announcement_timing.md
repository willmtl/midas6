# ttt_62_announcement_timing

Item 62, uncertain announcement times (stock-level part; the option-decision part needs chains). EODHD earnings events
for PIT top-500 names, live, 2020+. For events with a known BeforeMarket/AfterMarket stamp, recompute the reaction with
the WRONG assumption (window shifted by one session) and measure: absolute reaction error, sign flips, how often the
item-12/13 category (beat/miss x rose/fell/steady) changes, and the forward 21-session excess measured from the wrong
decision date. Also: share of events with no timing stamp per year, and whether 'the window with the larger absolute
excess move' recovers the true stamp (accuracy on known events), which would be the rule for filling unknown stamps.

Share of events without a timing stamp, by year (%):
```
report_date
2020    4.2
2021    3.7
2022    3.0
2023    3.1
2024    2.6
2025    3.8
2026    6.8
```

## Wrong-window effect

```
  period         stamp     n  med_abs_err  p90_abs_err  sign_flip  big_err_gt5  category_changed  infer_by_larger_move
0     IS  BeforeMarket  4814         3.12         8.80      47.96        30.62             51.39                 69.80
1     IS   AfterMarket  2862         3.80        10.27      51.33        38.19             57.97                 78.93
2    OOS  BeforeMarket  3570         3.71        10.99      47.84        38.21             52.61                 74.79
3    OOS   AfterMarket  2097         4.10        13.18      50.31        42.16             56.13                 80.11
```

Forward 21-session excess measured from the wrong decision date minus the right one: mean 0.00 pt, median 0.00, p5 -4.82, p95 4.94 (n 13294).

