# Analyst rating news split by trend (`analyst_trend`, 2026-12-22)

Analyst rating news split by the stock's trend at the event (analyst_ratings pooled every trend). Question: does an
upgrade make an uptrend go up faster, or a downtrend fall slower? Trend known the session before entry: up = close >
SMA50 > SMA200, down = close < SMA50 < SMA200, else mixed. Entry = analyst_ratings timing (pre-09:30 ET: that open, else
next open), same universe ($3+, $1M median dollar volume, one event per ticker per 30 days). Outcome = open -> close h-1
sessions later, minus the same-day mean of every universe stock in the same trend state (the trend's own drift), so
excess > 0 in an uptrend = faster up, in a downtrend = slower down. Tails reported: median, share beating the same-day peer median, mean without the
top 1%; IS 2017-2020 vs OOS 2021+.
  deck-stack exec backend -- python -m engine.experiments.analyst_trend

## Verdict
Upgrades in an uptrend: mean excess 63d +1.67% IS / +1.58% OOS (t 3.8 / 4.8), but median -0.47 / -0.03 and mean without the top 1% only +0.32 / +0.39; 52% beat the peer median. So the "faster up" is a few big winners, not a typical stock. Upgrades in a downtrend do not slow the fall: 63d -0.11 IS / -0.99 OOS, median -1.5 / -2.1. pt_up20 and init_buy same pattern or weaker (init_buy up 63d OOS +0.06, median -1.55). Downgrades / target cuts: no clean short in any trend. Verdict: REFUTED as a typical-stock edge in either trend; the uptrend mean is a right tail (lottery). Caveat: t-stats assume independent events (same-day clustering overstates them).

## Output
```
state share of universe: {'up': 0.35, 'down': 0.25, 'mixed': 0.41}
     type trend per  h    n  mean     t  median  beat_med  mean_x_top1
  upgrade    up  IS  5 2587 +0.37 +3.39   +0.08    +52.18        +0.11
  upgrade    up  IS 21 2586 +0.63 +2.83   +0.06    +52.82        +0.02
  upgrade    up  IS 63 2566 +1.67 +3.75   -0.47    +52.57        +0.32
  upgrade    up OOS  5 4670 +0.30 +3.27   -0.02    +50.84        -0.01
  upgrade    up OOS 21 4654 +0.61 +3.20   +0.02    +52.54        -0.02
  upgrade    up OOS 63 4554 +1.58 +4.81   -0.03    +51.43        +0.39
  upgrade  down  IS  5 2374 +0.20 +1.41   +0.05    +51.68        -0.13
  upgrade  down  IS 21 2371 +0.60 +2.24   -0.18    +52.59        -0.04
  upgrade  down  IS 63 2359 -0.11 -0.24   -1.47    +53.07        -1.27
  upgrade  down OOS  5 3041 +0.12 +1.01   +0.04    +50.58        -0.15
  upgrade  down OOS 21 3026 +0.23 +0.97   -0.11    +51.72        -0.36
  upgrade  down OOS 63 2924 -0.99 -2.33   -2.10    +50.31        -2.10
  upgrade mixed  IS  5 3798 +0.16 +1.61   -0.11    +50.03        -0.14
  upgrade mixed  IS 21 3794 +0.30 +1.61   -0.14    +51.58        -0.22
  upgrade mixed  IS 63 3780 +0.86 +2.18   -0.95    +51.67        -0.39
  upgrade mixed OOS  5 5756 +0.20 +2.48   -0.01    +51.23        -0.08
  upgrade mixed OOS 21 5737 +0.24 +1.55   +0.04    +51.80        -0.27
  upgrade mixed OOS 63 5540 +0.52 +1.75   -0.40    +51.37        -0.58
 init_buy    up  IS  5 2061 +0.54 +3.73   +0.20    +53.28        +0.18
 init_buy    up  IS 21 2061 +1.27 +3.85   +0.36    +54.25        +0.47
 init_buy    up  IS 63 2048 +3.15 +4.82   +0.38    +53.42        +1.34
 init_buy    up OOS  5 3818 +0.26 +2.20   -0.02    +51.07        -0.13
 init_buy    up OOS 21 3792 +0.43 +1.71   -0.27    +50.90        -0.36
 init_buy    up OOS 63 3691 +0.06 +0.14   -1.55    +47.66        -1.41
 init_buy  down  IS  5  996 +0.15 +0.71   +0.05    +50.80        -0.18
 init_buy  down  IS 21  994 +0.89 +1.91   +0.35    +53.32        +0.18
 init_buy  down  IS 63  990 +0.12 +0.15   -0.76    +52.93        -0.95
 init_buy  down OOS  5 2466 +0.10 +0.72   +0.01    +50.36        -0.19
 init_buy  down OOS 21 2438 -0.23 -0.65   -0.48    +49.38        -1.10
 init_buy  down OOS 63 2325 -1.53 -2.53   -3.11    +47.83        -2.94
 init_buy mixed  IS  5 2166 +0.49 +3.68   +0.24    +53.23        +0.19
 init_buy mixed  IS 21 2161 +0.98 +3.62   +0.41    +53.31        +0.42
 init_buy mixed  IS 63 2148 +1.02 +1.99   -0.76    +51.86        -0.15
 init_buy mixed OOS  5 4387 -0.08 -0.73   -0.07    +50.01        -0.41
 init_buy mixed OOS 21 4347 +0.12 +0.53   -0.35    +49.92        -0.61
 init_buy mixed OOS 63 4173 -0.76 -1.81   -2.12    +47.74        -2.11
  pt_up20    up  IS  5 2654 +0.63 +3.31   +0.12    +52.52        +0.11
  pt_up20    up  IS 21 2649 +1.30 +3.62   +0.09    +53.11        +0.19
  pt_up20    up  IS 63 2614 +3.78 +6.27   +0.32    +56.12        +1.90
  pt_up20    up OOS  5 8717 +0.22 +2.40   -0.15    +49.63        -0.19
  pt_up20    up OOS 21 8680 +0.33 +2.01   -0.43    +49.55        -0.41
  pt_up20    up OOS 63 8378 +0.03 +0.11   -2.07    +46.56        -1.41
  pt_up20  down  IS  5  293 +0.57 +1.02   +0.15    +52.56        +0.21
  pt_up20  down  IS 21  293 +2.71 +2.57   +0.87    +58.70        +2.08
  pt_up20  down  IS 63  291 +3.67 +2.04   -1.83    +56.01        +2.28
  pt_up20  down OOS  5  451 +0.46 +1.12   -0.03    +50.33        +0.08
  pt_up20  down OOS 21  447 +0.08 +0.10   -0.75    +47.65        -0.58
  pt_up20  down OOS 63  425 -2.41 -1.86   -4.17    +47.06        -3.56
  pt_up20 mixed  IS  5 1605 +0.14 +0.55   -0.54    +48.66        -0.44
  pt_up20 mixed  IS 21 1603 +1.08 +2.93   -0.01    +53.77        +0.30
  pt_up20 mixed  IS 63 1585 +4.75 +5.82   +0.74    +56.15        +2.92
  pt_up20 mixed OOS  5 4102 +0.24 +1.80   +0.00    +50.32        -0.16
  pt_up20 mixed OOS 21 4092 +0.34 +1.36   -0.47    +49.22        -0.40
  pt_up20 mixed OOS 63 3921 +0.30 +0.63   -2.28    +47.16        -1.29
downgrade    up  IS  5 3009 +0.01 +0.10   -0.06    +49.98        -0.29
downgrade    up  IS 21 2993 +0.08 +0.41   -0.34    +50.45        -0.44
downgrade    up  IS 63 2920 +1.25 +3.16   -0.45    +51.51        +0.07
downgrade    up OOS  5 4571 -0.28 -2.45   -0.19    +48.50        -0.62
downgrade    up OOS 21 4531 -0.37 -1.97   -0.74    +47.38        -1.01
downgrade    up OOS 63 4302 -0.68 -2.18   -1.54    +47.14        -1.75
downgrade  down  IS  5 2435 +0.14 +0.75   +0.12    +51.95        -0.32
downgrade  down  IS 21 2433 +0.55 +1.86   +0.33    +54.21        -0.09
downgrade  down  IS 63 2415 +1.18 +2.12   -1.12    +52.71        -0.24
downgrade  down OOS  5 4387 +0.35 +2.73   -0.01    +50.63        -0.09
downgrade  down OOS 21 4374 +0.36 +1.53   -0.34    +49.93        -0.36
downgrade  down OOS 63 4221 -0.68 -1.65   -1.66    +50.39        -2.04
downgrade mixed  IS  5 3225 -0.34 -2.60   -0.17    +49.27        -0.67
downgrade mixed  IS 21 3218 -0.41 -1.91   -0.42    +49.44        -0.94
downgrade mixed  IS 63 3169 +0.71 +1.54   -0.98    +50.77        -0.73
downgrade mixed OOS  5 5005 -0.29 -3.19   -0.17    +49.19        -0.55
downgrade mixed OOS 21 4983 -0.03 -0.18   -0.35    +49.97        -0.62
downgrade mixed OOS 63 4726 -0.19 -0.60   -0.80    +50.21        -1.26
 pt_cut20    up  IS  5   78 -2.15 -2.00   -1.32    +43.59        -2.45
 pt_cut20    up  IS 21   78 +0.45 +0.11   -4.21    +39.74        -3.06
 pt_cut20    up  IS 63   77 -0.40 -0.09   -6.40    +42.86        -4.10
 pt_cut20    up OOS  5  337 -1.51 -2.63   -0.79    +45.10        -2.09
 pt_cut20    up OOS 21  332 +0.01 +0.01   -1.30    +45.48        -1.54
 pt_cut20    up OOS 63  294 +0.70 +0.33   -1.94    +46.26        -1.60
 pt_cut20  down  IS  5 2543 +0.46 +2.12   +0.10    +50.77        -0.08
 pt_cut20  down  IS 21 2541 +0.67 +1.93   -0.12    +53.33        -0.15
 pt_cut20  down  IS 63 2519 +2.13 +3.57   -1.07    +55.02        +0.62
 pt_cut20  down OOS  5 8373 +0.05 +0.56   -0.09    +49.85        -0.33
 pt_cut20  down OOS 21 8327 +0.20 +1.07   -0.57    +50.22        -0.55
 pt_cut20  down OOS 63 7909 -0.59 -1.74   -2.91    +49.21        -2.14
 pt_cut20 mixed  IS  5 1228 +0.05 +0.14   -0.29    +48.53        -0.53
 pt_cut20 mixed  IS 21 1225 +0.37 +0.84   +0.36    +52.41        -0.30
 pt_cut20 mixed  IS 63 1212 +4.86 +4.55   -0.33    +54.21        +2.51
 pt_cut20 mixed OOS  5 3734 -0.34 -2.51   -0.39    +47.56        -0.70
 pt_cut20 mixed OOS 21 3710 +0.00 +0.01   -0.70    +48.27        -0.77
 pt_cut20 mixed OOS 63 3488 +0.05 +0.10   -1.71    +49.23        -1.24

```
