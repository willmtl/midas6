# XLU holds up while yields rise (list 8 #4): refuted at the ETF level

Script `engine/experiments/xlu_yield_divergence.py`, output `xlu_yield_divergence.txt`. Data: XLU, SPY adjusted closes (2010+); 10y yield = Yahoo ^TNX (FRED timed out).

Rule: rolling 250-session OLS of XLU daily return on SPY return and the 10y change (past sessions only; average yield beta -5 bp XLU per bp). Signal: 10y up >= 15 bp over 5 sessions and XLU's 5-session residual z >= +1.5; one signal per 20 sessions. Forward XLU return from the signal close.

| group | n | 20d median | 20d sum IS 2011-23 | 20d sum OOS 2024+ | ex-best |
|---|---|---|---|---|---|
| signal (yields up, XLU holds) | 12 (9 IS / 3 OOS) | +0.33% | +12.6 (med +1.55) | -6.4 (med -4.36) | -0.5 |
| yields up, XLU as fitted | 54 | +0.11% | -1.3 | +32.7 | +14.9 |
| momentum (20d > 0), held 20d | 162 | +0.45% | +10.2 | +24.6 | +22.8 |
| all days | 3,998 | +0.86% | | | |

- The signal underperforms an average day (median +0.33% vs +0.86% at 20d; 10d +0.44% vs +0.46%). OOS is negative in 2 of 3 events. Without the best event (2022-03-08, +6.6%), the 20d sum is -0.5.
- Only 12 events in 16 years, so the rule has almost no sample. Loosening it to z >= 1.0 would give more events, but that would be fitting.
- No XLU call spread was priced, because the share effect fails. The plain momentum rule does better than the signal.
