# Intraday-stream screen for OOS Sharpe 3 (2026-12-22)

Script `engine/experiments/swing_wheel/stack_intraday_streams.py`, raw `stack_intraday_streams.txt`. Polygon 5-min bars fetched for every session (QQQ 2053 days 2017-01..2026-12, SPY 1896 days 2019-06..2026-12; half days skipped). Flat overnight, 1 bp per side, scaled to 10% vol on IS, weight k picked on IS on the OOS-2.60 mix, bar lift >= 2.24.

```
                                                          stream    IS   OOS  corr_OOS  lift(>=2.24)  k_IS  mix_all  mix_OOS  mix_2024
                                            SPY ORB 30m to close -0.19  0.01     -0.19          0.27   0.0     3.01     2.60      1.42
                                            QQQ ORB 30m to close -0.55  0.44      0.10          0.03   0.0     3.01     2.60      1.42
                             QQQ ORB 30m to close, calm (VIX<16)  0.18  0.08      0.00          0.01   0.1     3.01     2.59      1.44
                                         SPY end-of-day reversal -0.77  0.12      0.00          0.01   0.0     3.01     2.60      1.42
                                         QQQ end-of-day reversal -0.94  0.10      0.00          0.01   0.0     3.01     2.60      1.42
                               QQQ gap go |gap|>0.5% open->close  0.33 -0.22     -0.03         -0.02   0.1     3.01     2.59      1.42
                             SPY ORB 30m to close, calm (VIX<16)  0.33 -0.05      0.05         -0.04   0.1     3.00     2.56      1.28
                             QQQ gap fade |gap|>0.5% open->10:30  0.07 -0.20      0.02         -0.06   0.1     3.01     2.58      1.37
                               SPY gap go |gap|>0.5% open->close  0.51 -0.87     -0.21         -0.10   0.1     3.01     2.58      1.39
                             SPY gap fade |gap|>0.5% open->10:30 -0.66 -0.38      0.04         -0.24   0.0     3.01     2.60      1.42
QQQ intraday momentum (prev close->10:00 sign, hold 15:30-16:00) -0.81 -1.31      0.01         -1.80   0.0     3.01     2.60      1.42
SPY intraday momentum (prev close->10:00 sign, hold 15:30-16:00) -0.76 -1.86      0.06         -4.05   0.0     3.01     2.60      1.42
       QQQ end-of-day momentum (open->15:30 sign, hold last 30m) -0.39 -2.38     -0.00         -5.63   0.0     3.01     2.60      1.42
       SPY end-of-day momentum (open->15:30 sign, hold last 30m) -0.74 -2.97     -0.00         -8.84   0.0     3.01     2.60      1.42
```

- **No intraday stream clears the bar; none even earns OOS** after 1 bp/side. Intraday momentum (Gao et al.) and end-of-day momentum are strongly negative 2020-2026 (fees + reversal regime); the reversals are ~0 after fees. ORB and gap trades ~0.
- Across ~90 streams (sharpe3.py rounds 1-21, stack_new_streams, stack_opt_streams, this screen), **OOS ceiling stays 2.60 (half-spread calendar) / 2.77 (mid)**.
