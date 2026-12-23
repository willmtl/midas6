# Options-stream screen for OOS Sharpe 3 (2026-12-22, user picked "More options streams")

Script `engine/experiments/swing_wheel/stack_opt_streams.py`, raw `stack_opt_streams.txt`. QQQ/SPY 15:50 chains 2020-2026, natural fills (buy ask / sell bid), held to expiry, intrinsic vs 15:50 parity spot. Each stream scaled to 10% vol on IS; weight k picked on IS on the OOS-2.60 mix; bar as in stack_new_streams.md (lift >= 2.24).

```
                                          stream    IS   OOS  corr_OOS  lift(>=2.24)  k_IS  mix_all  mix_OOS  mix_2024
                   QQQ weekly put ratio 1x2 1/4%  0.30  0.47     -0.05          0.37  0.10     3.03     2.64      1.43
                SPY 1DTE short call 1% (calm up) -0.46  0.20     -0.12          0.25  0.00     3.01     2.60      1.42
                QQQ 1DTE short call 1% (calm up) -0.33  0.04     -0.15          0.18  0.00     3.01     2.60      1.42
                      SPY 1DTE short strangle 1%  1.07  0.06     -0.05          0.04  0.50     3.05     2.45      1.57
        QQQ weekly call ratio 1x2 1/3% (calm up)  1.07  0.25      0.02          0.04  0.50     3.03     2.44      1.66
SPY 30DTE long call spread 0/5% weekly (calm up)  0.71  0.04      0.03         -0.00  0.25     3.01     2.50      1.89
                       SPY 1DTE iron condor 1/2% -0.54  0.15      0.07         -0.00  0.00     3.01     2.60      1.42
                      QQQ 1DTE short strangle 1%  1.42 -0.20     -0.05         -0.01  1.00     3.08     2.17      1.22
                   SPY weekly put ratio 1x2 1/4%  0.28 -0.37     -0.10         -0.01  0.10     3.01     2.59      1.37
QQQ 30DTE long call spread 0/5% weekly (calm up)  0.70 -0.14      0.04         -0.06  0.25     2.99     2.45      1.64
        SPY 30DTE long call ATM weekly (calm up)  0.69 -0.16      0.04         -0.07  0.25     2.99     2.47      1.79
                   SPY weekly long put 5% (tail) -0.68 -0.44     -0.06         -0.08  0.00     3.01     2.60      1.42
        QQQ 30DTE long call ATM weekly (calm up)  0.67 -0.39      0.05         -0.26  0.25     2.96     2.40      1.57
        SPY weekly call ratio 1x2 1/3% (calm up)  0.72 -0.47      0.03         -0.29  0.25     3.00     2.49      1.38
               QQQ weekly short call spread 2/4% -1.08 -0.95     -0.10         -0.47  0.00     3.01     2.60      1.42
                       QQQ 1DTE iron condor 1/2% -1.02 -0.60      0.04         -0.50  0.00     3.01     2.60      1.42
                  SPY 1DTE long butterfly ATM 1% -2.63 -0.74     -0.01         -0.50  0.00     3.01     2.60      1.42
               SPY weekly short call spread 2/4% -0.59 -0.99     -0.08         -0.63  0.00     3.01     2.60      1.42
                   QQQ weekly long put 5% (tail) -1.35 -1.19     -0.07         -0.99  0.00     3.01     2.60      1.42
                  QQQ 1DTE long butterfly ATM 1% -3.74 -1.62     -0.04         -2.33  0.00     3.01     2.60      1.42
```

- **No options stream clears the bar** (best lift 0.37: QQQ weekly put ratio 1x2 1/4%, mix OOS 2.64).
- Calm-up call structures (30DTE long calls / call spreads, call ratios) earn in-sample (~0.7-1.1) and lift 2024 (to 1.6-1.9) but are flat or negative OOS overall, so the IS-picked weight lowers mix OOS to 2.40-2.50.
- 1DTE structures at natural fills: the spread eats the edge (iron condor, butterfly, short calls all <= 0.2 OOS).
- With ~70 streams tested (sharpe3.py rounds 1-21, stack_new_streams, this screen), **OOS Sharpe ceiling stays 2.60 (half spread) / 2.77 (mid)**.
