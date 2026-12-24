# List 12 ideas 82, 85, 88, 90: hedge instruments (engine/experiments/hedge_instruments.py)

Option P&L per trade in units of debit (BS at the cached chain's IV), IS 2020-23 / OOS 2024+.

## Verdicts (2026-12-24)
- 90 KRE vs XLF put spreads after SPY 5d <= -3%: refuted. Both lose about the whole debit (median -1.0, 0-6% wins), IS and OOS.
- 88 stocks and bonds both fall (QQQ and TLT 5d <= -2%): refuted. QQQ put spread IS sum +3.96 but +0.57 without the top 2; OOS -0.64 (median -0.16). GLD calls and UUP shares about 0.
- 82 XOP lagging XLE by 3%+ while oil (USO stand-in for WTI) rises 3%+ in 5d: refuted. 4-5 IS trades, 0% wins on XOP calls, XLE puts or the pair; no OOS trades. Shares spread about 0.
- 85 DJIA splits (DIA minus SPY 30d ATM straddle / spot): no tradable effect. AAPL 2020 gap +0.47 flat through the split; WMT 2024 -0.20 to -0.47, inside the 0.29 sd of a 10-session change. Two events.

```
== 90 KRE vs XLF put spreads, SPY 5d <= -3%
  KRE 1.0/0.92                 IS: n 24 median -1.01 win 0% sum -24.38 best -0.20 (2022-01-19) sum ex-top2 -23.85
  KRE 1.0/0.92                 OOS: n 17 median -1.00 win 6% sum -16.03 best +0.37 (2025-02-26) sum ex-top2 -16.27
  KRE 0.97/0.9                 IS: n 23 median -0.99 win 0% sum -27.22 best -0.35 (2022-01-19) sum ex-top2 -26.45
  KRE 0.97/0.9                 OOS: n 17 median -1.12 win 0% sum -21.23 best -0.27 (2025-02-26) sum ex-top2 -20.50
  KRE shares (short)           IS: n 25 median +0.00 win 52% sum +0.10 best +0.31 (2020-02-24) sum ex-top2 -0.46
  KRE shares (short)           OOS: n 17 median -0.03 win 35% sum -0.24 best +0.14 (2023-03-10) sum ex-top2 -0.47
  XLF 1.0/0.92                 IS: n 25 median -0.70 win 20% sum -14.78 best +0.98 (2022-09-16) sum ex-top2 -16.47
  XLF 1.0/0.92                 OOS: n 17 median -0.87 win 24% sum -12.15 best +1.07 (2023-09-21) sum ex-top2 -13.93
  XLF 0.97/0.9                 IS: n 25 median -0.77 win 20% sum -14.05 best +0.94 (2022-09-16) sum ex-top2 -15.71
  XLF 0.97/0.9                 OOS: n 17 median -0.97 win 12% sum -22.54 best +0.93 (2023-09-21) sum ex-top2 -23.53
  XLF shares (short)           IS: n 25 median -0.02 win 40% sum -0.04 best +0.23 (2020-02-24) sum ex-top2 -0.50
  XLF shares (short)           OOS: n 17 median -0.02 win 35% sum -0.26 best +0.06 (2025-02-26) sum ex-top2 -0.39
== 88 stocks and bonds both fall: QQQ 5d <= -2% and TLT 5d <= -2%
  QQQ put 1.0/0.92             IS: n 19 median +0.01 win 53% sum +3.96 best +1.88 (2022-08-19) sum ex-top2 +0.57
  QQQ put 1.0/0.92             OOS: n 16 median -0.16 win 44% sum -0.64 best +1.56 (2024-07-24) sum ex-top2 -3.36
  GLD call 1.0/1.06            IS: n 19 median +0.03 win 53% sum +2.84 best +1.70 (2021-05-12) sum ex-top2 -0.41
  GLD call 1.0/1.06            OOS: n 16 median -0.12 win 50% sum +0.92 best +1.29 (2024-04-04) sum ex-top2 -1.57
  UUP shares x10               IS: n 19 median -0.04 win 42% sum +0.07 best +0.29 (2022-04-21) sum ex-top2 -0.48
  UUP shares x10               OOS: n 16 median +0.03 win 56% sum +0.10 best +0.22 (2023-02-09) sum ex-top2 -0.33
== 82 XOP lags XLE >= 3% while WTI 5d >= +3%
  XOP call 1.0/1.08            IS: n  4 median -0.67 win 0% sum -2.63 best -0.05 (2020-05-07) sum ex-top2 -2.01
  XOP call 1.0/1.08            OOS: none
  XLE put 1.0/0.94             IS: n  5 median -0.77 win 0% sum -4.30 best -0.16 (2020-06-22) sum ex-top2 -3.48
  XLE put 1.0/0.94             OOS: none
  pair (half each)             IS: n  4 median -0.54 win 0% sum -2.98 best -0.41 (2020-05-07) sum ex-top2 -2.11
  pair (half each)             OOS: none
  shares XOP-XLE               IS: n  5 median -0.02 win 20% sum +3.50 best +3.62 (2020-03-25) sum ex-top2 -0.13
  shares XOP-XLE               OOS: none
  control: lag, any oil        IS: n 24 median -0.01 win 42% sum +3.45 best +3.62 (2020-03-25) sum ex-top2 -0.26
  control: lag, any oil        OOS: n 12 median -0.01 win 42% sum -0.02 best +0.03 (2026-08-06) sum ex-top2 -0.07
== 85 DJIA splits: 30d ATM straddle / spot (DIA minus SPY), sessions -5 / -1 / +1 / +5
  AAPL 4:1 2020-08-31: +0.47 +0.48 +0.46 +0.45 (pct of spot)
  WMT 3:1 2024-02-26: -0.20 -0.19 -0.21 -0.47 (pct of spot)
  all months: median -0.18, sd of 10-session change 0.29
```
