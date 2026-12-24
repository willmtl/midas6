# ttt_67_short_sessions

Item 67, volatility around shortened sessions (QQQ, SPY replication; 16:15 EOD chains). Half-day sessions (13:00 close) found
from the XNYS calendar (exchange_calendars early closes). For contracts expiring on a half day, observed at the close 1-7 calendar
days earlier: (1) mechanical IV sensitivity: BS IV with T to 16:00 (what every script and the live bot use) vs T to the true
13:00 cutoff, by DTE; delta and the expected move depend only on sigma*sqrt(T), so strike choice by delta is unchanged and only
IV-level signals move (z-scores, IV/RV, cross-expiry comparisons) - the strike change count checks this. (2) does the market price
the lost hours: Q = ATM total variance of the expiry / (that session's ~7-DTE ATM IV^2 * T), half-day expiries vs every other
expiry with the same DTE (Welch t). (3) realized: the half session's squared close-to-close return / (7-DTE ATM IV^2 / 252)
vs ordinary sessions.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_67_short_sessions.py
shortcut: few independent events (about 13 half days 2020-2026, fewer with an expiry), so IS/OOS t are reported but the pass rule
  cannot realistically be met; ETF options on half days stop at 13:00 (13:15 for some index products, ignored).

QQQ half days found: 14: 2020-11-27, 2020-12-24, 2021-11-26, 2022-11-25, 2023-07-03, 2023-11-24, 2024-07-03, 2024-11-29, 2024-12-24, 2025-07-03, 2025-11-28, 2025-12-24, 2026-11-27, 2026-12-24

QQQ mechanical IV change, true 13:00 cutoff vs 16:00 (OTM contracts expiring on a half day):
```
          n  obs_days  iv_ratio_med  iv_pts_med
dte                                            
1     232.0       5.0         1.070       1.501
2     678.0      11.0         1.033       0.794
3    1020.0      11.0         1.022       0.616
4     902.0       9.0         1.016       0.470
5     319.0       4.0         1.013       0.253
6     673.0       7.0         1.011       0.225
7    1489.0      14.0         1.009       0.231
```
0.20-delta put strike changes with the cutoff: 0 of 45 (date, expiry) picks.
QQQ dte 1: Q median half-day expiries 0.819 (n 5) vs normal 1.346; trading-hours share if only regular hours carry variance: 0.54 of a session lost on the expiry day
QQQ dte 2: Q median half-day expiries 0.701 (n 11) vs normal 1.348; trading-hours share if only regular hours carry variance: 0.54 of a session lost on the expiry day
QQQ dte 3: Q median half-day expiries 1.017 (n 11) vs normal 1.208; trading-hours share if only regular hours carry variance: 0.54 of a session lost on the expiry day
QQQ dte 4: Q median half-day expiries 1.093 (n 9) vs normal 0.833; trading-hours share if only regular hours carry variance: 0.54 of a session lost on the expiry day
QQQ realized: half-session r^2/(IV7^2/252) median 0.73 vs normal 0.39

SPY half days found: 14: 2020-11-27, 2020-12-24, 2021-11-26, 2022-11-25, 2023-07-03, 2023-11-24, 2024-07-03, 2024-11-29, 2024-12-24, 2025-07-03, 2025-11-28, 2025-12-24, 2026-11-27, 2026-12-24

SPY mechanical IV change, true 13:00 cutoff vs 16:00 (OTM contracts expiring on a half day):
```
          n  obs_days  iv_ratio_med  iv_pts_med
dte                                            
1     219.0       5.0         1.070       1.362
2     675.0      11.0         1.033       0.735
3    1040.0      11.0         1.021       0.514
4     997.0       9.0         1.016       0.414
5     292.0       4.0         1.013       0.194
6     619.0       7.0         1.011       0.181
7    1613.0      14.0         1.009       0.207
```
0.20-delta put strike changes with the cutoff: 0 of 45 (date, expiry) picks.
SPY dte 1: Q median half-day expiries 1.000 (n 5) vs normal 1.371; trading-hours share if only regular hours carry variance: 0.54 of a session lost on the expiry day
SPY dte 2: Q median half-day expiries 0.734 (n 11) vs normal 1.348; trading-hours share if only regular hours carry variance: 0.54 of a session lost on the expiry day
SPY dte 3: Q median half-day expiries 1.131 (n 11) vs normal 1.175; trading-hours share if only regular hours carry variance: 0.54 of a session lost on the expiry day
SPY dte 4: Q median half-day expiries 1.036 (n 9) vs normal 0.855; trading-hours share if only regular hours carry variance: 0.54 of a session lost on the expiry day
SPY realized: half-session r^2/(IV7^2/252) median 0.69 vs normal 0.37


## Tests (Welch t; BH across all rows)

```
                                                      test      m_is    t_is    m_oos   t_oos     m_all    t_all  n_all         q  pass
    QQQ Q (priced var ratio) half - normal expiries, dte 1       NaN     NaN  -0.5624  -4.448   -0.6386   -5.705      5 3.871e-08 False
    QQQ Q (priced var ratio) half - normal expiries, dte 2   -0.8144  -10.01  -0.4968  -3.984   -0.6414   -7.301     11 2.864e-12  True
    QQQ Q (priced var ratio) half - normal expiries, dte 3  -0.08134  -0.436 -0.01677 -0.2005   -0.0457  -0.5123     11    0.7606 False
    QQQ Q (priced var ratio) half - normal expiries, dte 4     0.101   1.392   0.1348    1.76    0.1201    2.451      9   0.02847 False
QQQ realized half-session r^2 / (IV7^2/252): half - normal    -0.194 -0.3786   0.1451   0.658 -0.005517 -0.02131     13     0.983 False
    SPY Q (priced var ratio) half - normal expiries, dte 1       NaN     NaN  -0.5262  -2.801   -0.4979   -3.208      5  0.003347 False
    SPY Q (priced var ratio) half - normal expiries, dte 2    -0.819  -9.083  -0.4323  -3.966   -0.6093     -6.8     11 5.243e-11  True
    SPY Q (priced var ratio) half - normal expiries, dte 3  -0.06613 -0.6985   0.1305   1.576   0.02269   0.3269     11    0.8264 False
    SPY Q (priced var ratio) half - normal expiries, dte 4 -0.009492 -0.2228    0.183   2.866    0.0785    1.834      9    0.1111 False
SPY realized half-session r^2 / (IV7^2/252): half - normal     1.042  0.5575    0.177  0.8013    0.5799   0.6938     13    0.6969 False
```

**Verdict:** passes: QQQ Q (priced var ratio) half - normal expiries, dte 2; SPY Q (priced var ratio) half - normal expiries, dte 2.

Reading: a Q gap at dte 1-2 means the market prices half-day expiries with less variance than a normal expiry (the lost afternoon, and for the Black Friday expiry the Thanksgiving holiday inside the window - not separable with 14 events); BS with T to 16:00 understates their IV by 0.2-1.5 vol pts, which never moves the 0.20-delta strike (delta depends on sigma*sqrt(T) only). Realized half sessions show no difference. Nothing to change in the wheel; IV-level signals that compare a half-day expiry with normal ones should use T to 13:00.

