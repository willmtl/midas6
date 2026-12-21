# crypto_intraday_momentum

Output of `engine/experiments/crypto_intraday_momentum.py` (2026-12-21); verdict in RESEARCH_LOG.

```
top 10 sleeves by IS (coin, N hours, hold H, long-short):
               IS   OOS
SOL 96 4  1  1.20  0.10
    12 24 1  1.18 -0.54
    96 24 1  1.11  0.41
       1  1  1.09 -0.09
    24 24 1  1.01 -0.50
    48 24 1  0.95  0.36
       1  1  0.73 -0.46
       4  1  0.71  0.33
    3  24 1  0.70 -0.06
ETH 12 24 1  0.69 -1.31
OOS Sharpe > 1.5 among all 126: 0, IS>1 and OOS>1: 0
buy & hold IS/OOS: {'BTC': (np.float64(-0.4), np.float64(0.78)), 'ETH': (np.float64(-0.15), np.float64(0.41)), 'SOL': (np.float64(-1.34), np.float64(0.97))}
ensemble long-flat H=1: IS -2.34 OOS -1.95
ensemble long-flat H=4: IS -1.59 OOS -0.46
ensemble long-flat H=24: IS -0.39 OOS 0.47
stack 2.63 / 2.20
stack + 0.05 x best IS sleeve ('SOL', np.int64(96), np.int64(4), np.int64(1)): IS 3.05 OOS 2.13
stack + 0.1 x best IS sleeve ('SOL', np.int64(96), np.int64(4), np.int64(1)): IS 3.16 OOS 1.96
stack + 0.2 x best IS sleeve ('SOL', np.int64(96), np.int64(4), np.int64(1)): IS 2.86 OOS 1.54
stack + 0.5 x best IS sleeve ('SOL', np.int64(96), np.int64(4), np.int64(1)): IS 2.06 OOS 0.83
stack + 1 x best IS sleeve ('SOL', np.int64(96), np.int64(4), np.int64(1)): IS 1.64 OOS 0.47
```
