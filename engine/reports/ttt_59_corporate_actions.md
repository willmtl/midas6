# ttt_59_corporate_actions

Item 59, corporate-action invariance. Do economically equivalent price representations give the same research answer?
Universe: PIT top 500 (delisted kept), month-end closes 2017-01..2026-11. Four representations of the same prices:
  A  DB closes (split-adjusted, what the research uses)
  B  Polygon grouped raw closes (adjusted=false) re-adjusted here with the Polygon split list: divide by the product of
     split_to/split_from for every split executed after the date (independent rebuild of A)
  C  raw closes, not adjusted (the wrong representation: a split shows as a crash)
  D  A times a random per-ticker constant (share-count rescaling; return signals must be unchanged)
Signals at month end t, each from its own representation: mom = close(t-1)/close(t-12) - 1, rev = close(t)/close(t-1) - 1,
high = close(t) / max(close t-12..t) (month-end proxy of 52-week-high proximity); outcome = next month return computed
from the same representation (so C's fake crashes enter both signal and outcome). Book = top quintile - bottom quintile,
equal weight. Also: the $5 price filter (price-level rules need the price actually traded, i.e. raw, not adjusted), and a
daily audit of DB closes on split execution dates (an unadjusted split leaves a jump of about the split ratio).
IS 2020-23, OOS 2024+; last full month Nov 2026.

Month ends 119 (119 with a grouped raw file); names in both panel and raw 763; Polygon splits applied 421; names with no cached split list 278.

## Q5-Q1 books by representation (% per month)

```
                  rep signal   m_is   t_is  m_oos  t_oos   n  omega  sharpe    p95      p5
0       A DB adjusted    mom  0.017  0.016  0.680  0.765  82  1.134   0.157  7.180 -10.109
1       A DB adjusted    rev  0.040  0.044  0.763  0.888  82  1.191   0.203  7.659 -11.690
2       A DB adjusted   high -0.853 -0.718  0.274  0.376  82  0.844  -0.195  7.008 -12.154
3   B raw re-adjusted    mom  0.020  0.018  0.654  0.737  82  1.127   0.150  7.751  -9.770
4   B raw re-adjusted    rev -1.306 -0.817  0.814  0.933  82  0.834  -0.163  7.917 -12.972
5   B raw re-adjusted   high -0.813 -0.700  0.222  0.297  82  0.844  -0.197  6.843 -13.721
6    C raw unadjusted    mom -2.234 -0.763  0.185  0.210  82  0.667  -0.269  9.881  -8.185
7    C raw unadjusted    rev -3.576 -1.174  0.705  0.828  82  0.541  -0.377  7.944 -12.973
8    C raw unadjusted   high -3.224 -1.054  0.009  0.012  82  0.514  -0.397  6.577 -12.272
9      D A x constant    mom  0.017  0.016  0.680  0.765  82  1.134   0.157  7.180 -10.109
10     D A x constant    rev  0.040  0.044  0.763  0.888  82  1.191   0.203  7.659 -11.690
11     D A x constant   high -0.853 -0.718  0.274  0.376  82  0.844  -0.195  7.008 -12.154
```

## Difference vs A (pp per month) and signal rank correlation

```
                 rep signal  mean_abs_diff_pp  max_abs_diff_pp  months_diff_gt_1pp  rank_corr_vs_A_median  rank_corr_min
0  B raw re-adjusted    mom             0.572            5.069                  14                  0.984          0.957
1  B raw re-adjusted    rev             1.104           58.464                   4                  0.993          0.975
2  B raw re-adjusted   high             0.555            4.493                  12                  0.984          0.952
3   C raw unadjusted    mom             2.286          115.762                  25                  0.963          0.902
4   C raw unadjusted    rev             2.497          106.736                   9                  0.990          0.962
5   C raw unadjusted   high             2.195          114.301                  24                  0.965          0.899
6     D A x constant    mom             0.000            0.000                   0                  1.000          1.000
7     D A x constant    rev             0.000            0.000                   0                  1.000          1.000
8     D A x constant   high             0.000            0.000                   0                  1.000          1.000
```

## $5 filter: names below $5 (A adjusted vs raw traded price), month ends 2020+

mean per month: A 4.5, raw 3.5, classified differently 2.4 (max 11).

## DB split audit (daily, split execution dates 2017+)

split dates checked 104, DB close looks unadjusted (jump ~ split ratio) 0.

```
none
```

