# New idea 1: theta-per-day expiry picker for the weekly QQQ put (2026-12-26)

**Verdict: LEAD (standalone put leg), still to test inside the stack.**
- Rule: each Friday at 15:50, sell the 0.20-delta QQQ put in the 4-10 DTE expiry that pays the most bid / strike / DTE.
- Against always selling the 7 DTE put:
  - CAGR 9.49 vs 8.38; Sharpe 1.93 vs 1.27; max DD -7.3 vs -9.3.
  - Drop top 5 weeks: Sharpe 1.78 vs 1.14.
  - IS Sharpe 1.99 vs 2.03 (equal). OOS 1.92 vs 0.47: the gain is OOS only.
- Fills at the bid. Capital sits idle from expiry to the next Friday, so the comparison is conservative for the picker.
- The picker mostly takes a Tuesday or Wednesday expiry (4-5 DTE). Before 2022 only Mon/Wed/Fri expiries existed, which
  explains the IS tie.
- Including 3 DTE (Monday) lowers CAGR (8.98). Always taking the shortest expiry is worse (5.46 / 1.18).
- Next: swap it into the stack's weekly put leg (stack_equity_dump) before adopting.

Script: `engine/experiments/ideas100b/n01_expiry.py` (chain_1550, Friday entries, cash-secured, settled on the 16:00 close).

```
always nearest 7 DTE               trades 348 CAGR   8.38 Shrp  1.27 DD   -9.25 | IS  2.03 OOS  0.47 | drop top 5 wks  1.14 | worst  -7.31 assigned 14.9% | DTE used {6: 13, 7: 335}
highest credit per day (1-10 DTE)  trades 348 CAGR   8.98 Shrp  1.90 DD   -7.31 | IS  1.87 OOS  2.16 | drop top 5 wks  1.76 | worst  -7.31 assigned 13.2% | DTE used {3: 51, 4: 70, 5: 91, 6: 42, 7: 94}
highest credit per day (4-10 DTE)  trades 348 CAGR   9.49 Shrp  1.93 DD   -7.31 | IS  1.99 OOS  1.92 | drop top 5 wks  1.78 | worst  -7.31 assigned 13.5% | DTE used {4: 85, 5: 107, 6: 48, 7: 108}
always shortest (1-3 DTE, else 7)  trades 348 CAGR   5.46 Shrp  1.18 DD   -7.31 | IS  1.24 OOS  1.16 | drop top 5 wks  1.01 | worst  -7.31 assigned 12.4% | DTE used {3: 254, 6: 4, 7: 90}
```
