# ttt_22_assignment_recovery

Item 22, assignment recovery after a QQQ put assignment. Put leg as the live wheel: sell the ~0.20-delta put in the expiry
closest to 7 DTE (16:15 EOD chain, at the bid, spread <= 10% of mid + 0.05), hold to expiry, a new put the next session; assigned
when the expiry close < K. For every assignment, replay the next H sessions (21, 63) holding 100 shares at cost K under:
none (hold shares), immediate (0.50-delta ~7-DTE call at the bid from the first session after assignment, a new one the session
after each expiry), live (same call only on the live rule's down+intra days, engine/live/wheel_live.py call_signal), basis
(immediate but strike >= K), delay5 (from session 5), positive (from the first up close), normvol (from the first session the
7-DTE ATM IV <= its trailing 60-session median), partial (half the shares immediate, half none). Called away = expiry close >
call strike: cash at the strike, idle afterwards. Per event: total return on 100*K at H, premium, share value given up vs
holding (forgone upside), recovery time (first session the mark >= 100*K, short call marked at the 16:15 mid; censored at H).
Paired per-event differences vs none and vs live, month-clustered, IS 2020-23 / OOS 2024+, BH across the item.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_22_assignment_recovery.py
shortcut: cash earns 0 (T-bills ignored: favours holding shares a little), no dividends on held shares (QQQ ~0.6%/yr, same
  for all policies until called away), puts keep being sold through recovery windows so events overlap (month clustering).

Put cycles 1752 sessions, assignments 46 (2020-02-28..2026-11-05; IS 28, OOS 18).

## H = 21 sessions (per event, % of assignment notional 100*K)

```
           ret_mean  ret_q10  ret_q50  ret_q90  omega  prem  forgone  rec_med  unrecovered  called
none          -0.84   -11.77    -0.33     7.96   0.74  0.00     0.00      4.0        26.09    0.00
immediate     -1.48    -4.78    -0.58     1.76   0.25  2.56     3.20      6.0        45.65   95.65
live          -0.69    -6.48    -1.20     6.75   0.70  1.45     1.30     18.0        47.83   58.70
delay5        -1.60    -8.58    -0.96     4.49   0.44  2.65     3.41      4.0        34.78   82.61
positive      -1.56    -6.76    -0.18     1.84   0.28  2.62     3.35      5.5        36.96   91.30
normvol       -0.67    -8.55     0.25     4.62   0.69  1.46     1.30      4.0        28.26   63.04
basis         -1.47   -10.45     0.99     2.37   0.43  1.26     1.89      5.0        21.74   65.22
partial       -1.16    -8.04    -0.57     4.55   0.53  1.28     1.60      6.0        23.91   47.83
```

## H = 63 sessions (per event, % of assignment notional 100*K)

```
           ret_mean  ret_q10  ret_q50  ret_q90  omega  prem  forgone  rec_med  unrecovered  called
none           2.00   -10.95     2.36    14.44   1.64  0.00     0.00      4.0        17.39    0.00
immediate     -1.46    -4.78    -0.58     1.76   0.26  2.56     6.02      6.0        45.65  100.00
live           1.91    -5.51    -0.68    14.93   2.05  1.78     1.87     18.0        43.48   73.91
delay5        -1.46    -7.43    -0.96     4.49   0.46  2.86     6.32      4.0        34.78  100.00
positive      -1.47    -6.68    -0.18     1.95   0.30  2.72     6.19      5.5        36.96  100.00
normvol       -0.02    -5.64     0.27     4.62   0.99  1.97     3.99      4.0        26.09   95.65
basis          0.05    -6.43     1.49     3.41   1.03  1.52     3.47      5.0        15.22   80.43
partial        0.27    -7.27     0.28     7.59   1.12  1.28     3.01      6.0        15.22   50.00
```

## Paired per-event return differences (month-clustered t; BH across all rows)

```
                    test       m_is     t_is     m_oos   t_oos      m_all   t_all  n_all       q  pass
H21 immediate - none ret   -0.01634   -1.327  -0.01088  -1.177   -0.01424  -1.717     46  0.1176 False
H21 immediate - live ret   -0.01592   -1.896 -0.003362  -0.533   -0.01109  -1.934     46  0.1124 False
     H21 live - none ret -0.0004237 -0.04945 -0.007519 -0.7489  -0.003153 -0.4868     46  0.6786 False
   H21 delay5 - none ret   -0.01046   -1.113  -0.01663  -1.606   -0.01283  -1.846     46  0.1124 False
   H21 delay5 - live ret   -0.01003   -1.367 -0.009108 -0.9519  -0.009677  -1.684     46  0.1199 False
 H21 positive - none ret   -0.01536   -1.407  -0.01292  -1.517   -0.01442   -1.95     46  0.1124 False
 H21 positive - live ret   -0.01493   -1.758 -0.005396 -0.8839   -0.01127  -1.969     46  0.1124 False
  H21 normvol - none ret -0.0006825 -0.07855 -0.009348  -1.673  -0.004015 -0.6989     46  0.5478 False
  H21 normvol - live ret -0.0002588 -0.03482 -0.001829 -0.2069 -0.0008626 -0.1533     46  0.8781 False
    H21 basis - none ret   -0.01709    -1.96 -0.001192 -0.1933   -0.01098  -1.848     46  0.1124 False
    H21 basis - live ret   -0.01667   -1.793  0.006327  0.7245  -0.007823   -1.15     46  0.3098 False
  H21 partial - none ret  -0.008171   -1.327 -0.005441  -1.177  -0.007121  -1.717     46  0.1176 False
  H21 partial - live ret  -0.007747   -1.328  0.002079  0.2972  -0.003968 -0.8826     46  0.4461 False
H63 immediate - none ret   -0.04623   -2.001  -0.03969  -2.197   -0.04371  -2.791     46 0.01974  True
H63 immediate - live ret   -0.05833   -3.348  -0.01434  -1.032   -0.04141  -3.354     46 0.01167 False
     H63 live - none ret     0.0121   0.9289  -0.02535  -1.628  -0.002304 -0.2235     46  0.8561 False
   H63 delay5 - none ret   -0.03833   -1.807  -0.04828  -2.343   -0.04216   -2.79     46 0.01974 False
   H63 delay5 - live ret   -0.05043   -3.027  -0.02293  -1.243   -0.03986  -3.187     46 0.01245 False
 H63 positive - none ret   -0.04472   -1.946  -0.04141  -2.293   -0.04345  -2.787     46 0.01974 False
 H63 positive - live ret   -0.05682   -3.215  -0.01606  -1.167   -0.04114  -3.321     46 0.01167 False
  H63 normvol - none ret   -0.02008   -1.031  -0.03371  -2.139   -0.02533    -1.9     46  0.1124 False
  H63 normvol - live ret   -0.03218   -2.212 -0.008365 -0.6513   -0.02302  -2.239     46 0.07275 False
    H63 basis - none ret   -0.02965   -1.416  -0.01655  -1.008   -0.02461  -1.729     46  0.1176 False
    H63 basis - live ret   -0.04175   -2.357    0.0088  0.7212   -0.02231  -1.798     46  0.1172 False
  H63 partial - none ret   -0.02311   -2.001  -0.01985  -2.197   -0.02186  -2.791     46 0.01974  True
  H63 partial - live ret   -0.03521   -3.467  0.005504  0.4718   -0.01955   -2.37     46 0.05775 False
```

## Tails: H63 immediate - none (per event)

```
        n    q10    q50    q90     win   mean  mean_ex_top5  top5_share
IS   28.0 -0.184 -0.052  0.107  39.286 -0.033        -0.041     -20.349
OOS  18.0 -0.111 -0.031  0.027  33.333 -0.037        -0.044     -12.801
all  46.0 -0.179 -0.037  0.087  36.957 -0.035        -0.044     -22.513
```

## Tails: H63 live - none

```
        n    q10    q50    q90     win   mean  mean_ex_top5  top5_share
IS   28.0 -0.070  0.000  0.100  46.429  0.015         0.010      40.747
OOS  18.0 -0.090 -0.024  0.053  27.778 -0.026        -0.032     -16.018
all  46.0 -0.072  0.000  0.073  39.130 -0.001        -0.009    -848.125
```

**Verdict:** passes: H63 immediate - none ret; H63 partial - none ret.

