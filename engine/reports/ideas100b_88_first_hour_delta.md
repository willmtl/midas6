# Idea 88: first-hour range sets the put delta

**Verdict: REFUTED.** Picking the weekly QQQ put delta from the first-hour range (09:30-10:30 range divided by its prior 20-day mean, known at 10:30, sold at 15:50 Friday) does not beat a fixed 0.20 delta.

| QQQ weekly put, 15:50 Friday entry | Sharpe | IS 2020-23 | OOS 2024+ | ex 10 best cycles (bp/week) |
|---|---|---|---|---|
| fixed 0.20 delta | 1.42 | 2.17 | 0.61 | 15.2 |
| calm sells 0.25 / wild sells 0.15 | 1.39 | 2.23 | 0.47 | 14.3 |
| wild sells 0.25 / calm sells 0.15 | 1.34 | 1.87 | 0.75 | 14.5 |

- Each mapping wins in one half and loses in the other, so it is noise.
- With 0.20-delta returns split into calm / mid / wild first-hour buckets, the medians are flat in both halves: IS 34 / 42 / 44 bp, OOS 30 / 27 / 35 bp.
- Calm-morning weeks have the worst OOS tail (p5 -188 bp, mean -0.1 bp). That is the opposite of selling more delta on calm days.
- Variants: 2 mappings, with thresholds fixed in advance (0.8 / 1.25). No more were tried.
- 348 cycles. Fills at mid (puts.py shortcut), which affects every variant equally.

## Output

```
first-hour range days 2517 (2016-12-19 .. 2026-12-23); ratio quantiles 10%:0.55 25%:0.69 50%:0.92 75%:1.22 90%:1.61
cycles 348, with ratio 348; share calm (<0.8) 32%, wild (>1.25) 28%
fixed 0.15 delta                             n 348 CAGR   8.16 Shrp  1.48 DD   -7.35 | med  0.26 p5  -0.66 worst  -6.58 | down-wk mean  -0.03 assign  8.9% | IS Shrp  2.37 OOS  0.59
    ex 10 best cycles: mean   13.1 bp/wk, Sharpe  1.27; IS mean  21.5 OOS mean   7.0 bp
fixed 0.20 delta                             n 348 CAGR   9.53 Shrp  1.42 DD   -9.22 | med  0.35 p5  -1.40 worst  -7.30 | down-wk mean  -0.11 assign 14.9% | IS Shrp  2.17 OOS  0.61
    ex 10 best cycles: mean   15.2 bp/wk, Sharpe  1.21; IS mean  24.8 OOS mean   8.6 bp
fixed 0.25 delta                             n 348 CAGR   9.78 Shrp  1.25 DD  -10.17 | med  0.43 p5  -1.81 worst  -7.97 | down-wk mean  -0.25 assign 21.3% | IS Shrp  1.76 OOS  0.64
    ex 10 best cycles: mean   15.0 bp/wk, Sharpe  1.02; IS mean  24.6 OOS mean  10.3 bp
calm-sells-more (calm .25 / wild .15)        n 348 CAGR   9.08 Shrp  1.39 DD   -8.84 | med  0.35 p5  -1.49 worst  -6.58 | down-wk mean  -0.13 assign 14.7% | IS Shrp  2.23 OOS  0.47
    ex 10 best cycles: mean   14.3 bp/wk, Sharpe  1.16; IS mean  25.0 OOS mean   6.4 bp
wild-sells-more (wild .25 / calm .15)        n 348 CAGR   9.30 Shrp  1.34 DD   -9.62 | med  0.33 p5  -1.14 worst  -7.97 | down-wk mean  -0.14 assign 14.7% | IS Shrp  1.87 OOS  0.75
    ex 10 best cycles: mean   14.5 bp/wk, Sharpe  1.12; IS mean  22.5 OOS mean  10.9 bp

0.20-delta cycle return by first-hour-range bucket (bp): 
  IS: calm n 67 med  33.7 mean   25.0 p5   -117 | mid n 87 med  42.0 mean   25.8 p5   -120 | wild n 47 med  44.1 mean   22.7 p5      2
  OOS: calm n 46 med  29.7 mean   -0.1 p5   -188 | mid n 51 med  27.1 mean   18.5 p5    -64 | wild n 50 med  34.9 mean    6.4 p5   -111
```
