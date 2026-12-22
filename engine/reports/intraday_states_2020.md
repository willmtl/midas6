```
Intraday chart states at the close vs QQQ's next day, 2020-03..2026 (RESEARCH_LOG TODO 2026-12-21 after the Yahoo 1h/4h
test, items 1 and 3; untested idea 6a/6b). Polygon 5-min regular-hours bars (raw) resampled to 30m / 1h / 4h (9:30-13:30,
13:30-16:00). Features at the day's last bar (and at the 15:45 state the bot sees: bars through 15:45): RSI14, RSI > 70 / < 30,
MACD hist > 0 / rising / fading from + / turning from -, close vs EMA20, last bar return, down bars in a row, close location in
the bar; plus VWAP distance, last-hour volume share, opening-range (first 30m) position. Targets: next close/close, next gap
(open / close), next open->close. Binary features: mean on minus off; continuous: top minus bottom quintile (cut points from the
first half). Halves split at the middle session. Pass = same sign, |t| > 2 in both halves AND Benjamini-Hochberg q < 0.10 over
all tests (pooled p). Also: (a) intraday momentum (first 30 min return incl. overnight vs last 30 min, Gao-Han-Li-Zhou 2018),
(b) overnight vs intraday split of QQQ returns.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/intraday_states_2020.py
5-min bars 133502, sessions 1712 (2020-03-02..2026-12-21)

halves split 2023-07-26; tests 225; pass (both halves |t|>2, same sign, BH q<0.10): 4
single-half |t|>2 hits: h1 55, h2 15 (expected by chance ~10 each)
both halves |t|>2 same sign (before BH): 4

Top 25 by pooled p (effect = on minus off / top minus bottom quintile, pts of %):
      state          feature   target     h1   t h1     h2   t h2    all  n all    bh  pass
   1h close down bars in row next gap  0.315  3.426  0.185  2.349  0.249    420 0.009  True
30min close down bars in row next gap  0.299  3.459  0.153  1.981  0.226    419 0.011 False
   1h close              rsi next gap -0.295 -2.632 -0.251 -2.602 -0.273    342 0.013  True
   1h close              rsi next c/c -0.663 -3.645 -0.207 -1.345 -0.436    342 0.013 False
   4h close           rsi<30 next c/c  1.159  2.700  1.292  2.479  1.229     51 0.013  True
30min 15:45   close vs ema20 next c/c -0.810 -3.356 -0.185 -0.829 -0.592    255 0.024 False
   4h 15:45        close loc next c/c -0.654 -3.270 -0.208 -1.146 -0.460    286 0.030 False
   4h close        close loc next gap -0.310 -2.478 -0.225 -2.172 -0.275    288 0.030  True
30min close      macd rising next gap -0.240 -3.202 -0.055 -0.898 -0.149    812 0.038 False
   4h 15:45        close loc next gap -0.333 -2.693 -0.155 -1.441 -0.261    286 0.038 False
   1h close     last bar ret next gap -0.414 -2.653 -0.287 -1.669 -0.355    286 0.038 False
30min close     last bar ret next gap -0.414 -2.653 -0.287 -1.669 -0.355    286 0.038 False
30min close        vwap dist next c/c -0.625 -2.596 -0.398 -1.330 -0.582    233 0.038 False
   1h close        vwap dist next c/c -0.625 -2.596 -0.398 -1.330 -0.582    233 0.038 False
   4h close        vwap dist next c/c -0.625 -2.596 -0.398 -1.330 -0.582    233 0.038 False
30min 15:45              rsi next c/c -0.500 -2.651 -0.234 -1.474 -0.371    330 0.039 False
   4h close        close loc next c/c -0.555 -2.745 -0.216 -1.279 -0.407    288 0.039 False
   1h close down bars in row next c/c  0.471  3.161  0.103  0.786  0.292    420 0.041 False
   1h 15:45              rsi next c/c -0.563 -2.945 -0.153 -1.017 -0.355    347 0.041 False
   1h close   close vs ema20 next c/c -0.685 -2.990 -0.086 -0.423 -0.467    266 0.043 False
   1h 15:45              rsi next gap -0.200 -1.750 -0.224 -2.372 -0.213    347 0.043 False
30min close   close vs ema20 next c/c -0.692 -2.957 -0.066 -0.292 -0.483    253 0.049 False
30min 15:45 down bars in row next c/c  0.278  1.996  0.246  1.999  0.262    397 0.049 False
   4h close           rsi<30 next gap  0.601  1.957  0.690  1.958  0.649     51 0.052 False
   4h close     last bar ret next gap -0.369 -2.442 -0.170 -0.989 -0.322    248 0.052 False

(a) intraday momentum, last 30 min return (%) on first 30 min (incl. overnight) and 15:00-15:30:
  all: n 1708, beta 0.025, corr 0.066 (t 2.74); r12 corr 0.071 (t 2.94); timing last 30m by sign(r1): mean -0.005%/day, hit 0.485, q10/50/90 [-0.37, -0.007, 0.33]
     |r1| top quintile: n 342, corr 0.119, timing mean 0.005%
  h1: n 854, beta 0.054, corr 0.122 (t 3.60); r12 corr 0.098 (t 2.86); timing last 30m by sign(r1): mean -0.007%/day, hit 0.481, q10/50/90 [-0.44, -0.012, 0.385]
     |r1| top quintile: n 171, corr 0.213, timing mean 0.051%
  h2: n 854, beta -0.016, corr -0.054 (t -1.57); r12 corr 0.002 (t 0.05); timing last 30m by sign(r1): mean -0.004%/day, hit 0.489, q10/50/90 [-0.28, -0.004, 0.276]
     |r1| top quintile: n 171, corr -0.096, timing mean -0.026%

(b) overnight (close->open) vs intraday (open->close) QQQ, raw prices (dividends ignored):
  all: overnight 12.68%/yr (Sharpe 0.84, worst -9.46%), intraday 5.55%/yr (Sharpe 0.38, worst -6.07%)
  2020-23: overnight 6.98%/yr (Sharpe 0.49, worst -9.46%), intraday 11.43%/yr (Sharpe 0.63, worst -6.07%)
  2024+: overnight 20.51%/yr (Sharpe 1.36, worst -5.36%), intraday -1.61%/yr (Sharpe -0.01, worst -5.28%)
```
