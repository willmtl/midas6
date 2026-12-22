# New-stream screen for OOS Sharpe 3 (2026-12-22)

Script `engine/experiments/swing_wheel/stack_new_streams.py`, raw `stack_new_streams.txt`. Mix = stack c3 half spread + sleeve 12%/3% + shells .3 + flagship .1 + BTC .1: all 3.01, IS 3.30, **OOS 2.60**, 2024 1.42.

Bar: a stream with OOS Sharpe S2 and corr c lifts the tangency Sharpe to 3 only if (S2 - 2.6c)^2/(1-c^2) >= 2.24, i.e. S2 >= 1.5 uncorrelated. Weight k picked on IS from 0-0.5, overlay margin-charged.

```
                             stream    IS   OOS  corr_OOS  lift(>=2.24)  k_IS  mix_all  mix_OOS  mix_2024
              PIT momentum 12-1 L/S -0.45  0.78     -0.08          0.98  0.00     3.01     2.60      1.42
                  PIT composite L/S  0.50  0.44     -0.19          0.90  0.20     3.04     2.62      1.39
           USMV - SPY (low vol L/S) -0.85 -0.52     -0.49          0.75  0.00     3.01     2.60      1.42
             PIT earnings yield L/S  0.59  0.03     -0.25          0.49  0.20     3.06     2.61      1.22
        PIT gross profitability L/S  0.45  0.21     -0.06          0.14  0.00     3.01     2.60      1.42
         PIT reversal 5d weekly L/S  1.01  0.64      0.23          0.00  0.00     3.01     2.60      1.42
                      SOL 20d trend  1.68  0.36      0.19         -0.02  0.05     3.14     2.53      1.53
                      ETH 20d trend  1.23  0.47      0.26         -0.05  0.05     2.99     2.52      1.48
                         MTUM - SPY -0.47  0.37      0.28         -0.13  0.00     3.01     2.60      1.42
       country mom top2 6m, >0 only  0.04  0.45      0.37         -0.31  0.00     3.01     2.60      1.42
      QQQ 200d trend x2 when VIX<15  0.66  0.11      0.30         -0.48  0.05     2.99     2.55      1.37
          sector mom top3 minus SPY -0.29 -1.28     -0.13         -0.87  0.30     2.95     2.26      1.02
         PIT earnings drift SUE L/S -1.06 -1.11     -0.01         -1.17  0.00     3.01     2.60      1.42
         sector mom top3 6m monthly  0.60  0.32      0.54         -1.69  0.00     3.01     2.60      1.42
short TQQQ+SQQQ decay (daily rebal)  1.49 -2.81      0.04         -8.47  0.00     3.01     2.60      1.42
short UPRO+SPXU decay (daily rebal)  0.33 -4.06      0.01        -16.72  0.00     3.01     2.60      1.42
```

- **No stream clears the bar.** Best lift 0.98 (PIT momentum 12-1 L/S, negative IS so k=0). Crypto trend (ETH, SOL) correlates 0.2-0.26 with BTC already in the mix and lowers OOS. Leveraged-ETF decay shorts lose badly OOS. Sector/country momentum and factor ETFs correlate 0.3-0.5 with the mix.
- **Conclusion: with public daily data, OOS Sharpe 3 is not reachable on top of this mix; honest ceiling ~2.6 (half spread), 2.77 (mid calendar fills).** A stream that clears the bar must earn >= 1.5 Sharpe in 2024+ uncorrelated with short-vol/equity beta, which none of ~40 tested streams (sharpe3.py rounds 1-21 + this screen) does.
