# At-the-money covered call on the RSI(2) dip-buy sleeve: which expiration?

Script: `engine/experiments/rsi2_atm_call.py`. Question (user, 2026-12-24): sell an at-the-money call on shares the other
techniques hold, and find the expiration that maximises profit. The wheel already sells 0.50-delta 7-day calls on held
shares, so the test is on the live RSI(2) dip-buy sleeve (`engine/live/rsi2_live.py`), the only other live share holder.

Setup: every sleeve trade 2020-01 to 2026-12 (RSI(2) < 10 above the 200-day mean, sold at the first close above the
5-day mean; QQQ stands in for QQQM). On entry, sell 1 call per 100 shares, strike nearest the entry close, expiration
nearest T calendar days. Call still open on the exit day: bought back with the shares. Expiring first: ITM = called away
at the strike, OTM = shares held uncovered. Touch = sell at bid, buy at ask; mid = both at mid. Return per trade % of entry.

## Verdict

Refuted: no expiration beats holding the shares without a call. Best expirations are 2-5 days, which matches the
sleeve's median hold of 4-5 calendar days. Longer calls leave more time value to buy back, and pay the spread twice.

- 15:50 quotes (SPY QQQ IWM XLK, 134 trades): no call 86.6% total; best touch T5 76.1, T3 74.6, T2 74.0; best mid T5 86.3
  (a tie). OOS 2025-26: no call 37.9 vs best call T2 28.4. Calls lift the win rate from 72% to 87% and shrink the worst-5
  trades from -24.7 to -19.2, but cap the bounce, which is where the sleeve earns: up trades 142.3 -> 77.6-95.3.
- End-of-day 16:15 chains (14 ETFs, 447 trades): no call 183.2; every touch variant is negative (T3 -45.3, T30 -293.1):
  sector-ETF option spreads (EFA, EEM, XLU...) cost more than the premium. At mid T3 189.7 / T2 189.0 vs 183.2: within noise.
- 1-day calls are called away on 23-29% of trades, cutting the bounce short.

Not tested: out-of-the-money calls (0.20-0.30 delta), portfolio Sharpe (the smaller loss tail might help slightly),
early assignment before ex-dividend dates.

## Output, 15:50 quotes
```
SPY 65 trades 4124673 call quotes
QQQ 60 trades 3364002 call quotes
IWM 52 trades 1985585 call quotes
XLK 53 trades 481411 call quotes
CHAIN=1550  trades 134  tickers 4  median hold 4 cal days
per-trade return %: mean median win% | worst5 sum, best5 sum, sum w/o best5, total sum
       no call   0.65   1.03   72   -24.7   17.3    69.3    86.6
      T1 touch   0.49   0.57   86   -20.4   16.2    49.9    66.0   called  29%  dte 1
        T1 mid   0.54   0.63   86   -20.3   16.5    55.3    71.8
      T2 touch   0.55   0.67   87   -20.4   18.2    55.8    74.0   called  24%  dte 2
        T2 mid   0.60   0.73   87   -20.3   18.4    62.5    80.9
      T3 touch   0.56   0.68   86   -19.5   16.3    58.3    74.6   called  13%  dte 3
        T3 mid   0.62   0.75   86   -19.4   16.6    66.0    82.6
      T5 touch   0.57   0.72   87   -19.2   15.3    60.8    76.1   called   5%  dte 5
        T5 mid   0.64   0.79   87   -19.1   15.6    70.7    86.3
      T7 touch   0.52   0.70   89   -19.0    9.6    59.7    69.3   called   0%  dte 7
        T7 mid   0.59   0.79   89   -18.8   10.2    69.4    79.5
     T10 touch   0.53   0.70   90   -16.5    9.6    60.9    70.5   called   0%  dte 10
       T10 mid   0.60   0.79   90   -16.4   10.2    70.6    80.8
     T14 touch   0.47   0.66   89   -16.1    9.5    54.1    63.6   called   0%  dte 14
       T14 mid   0.59   0.76   89   -16.1   10.3    68.1    78.4
     T21 touch   0.47   0.60   87   -14.0    9.6    53.7    63.3   called   0%  dte 22
       T21 mid   0.56   0.69   87   -13.8   10.4    64.9    75.2
     T30 touch   0.45   0.58   85   -13.4    9.8    50.9    60.7   called   0%  dte 30
       T30 mid   0.55   0.67   85   -13.2   10.7    62.4    73.1
     T45 touch   0.42   0.56   81   -13.0    9.9    46.2    56.1   called   0%  dte 43
       T45 mid   0.54   0.65   85   -12.7   10.7    61.1    71.8

sum of returns % by year (touch fills)
      base    t1    t2    t3    t5    t7   t10   t14   t21   t30   t45
y                                                                     
2020  -0.6  10.1  10.1  10.6  10.2   3.8   5.3   4.5   4.5   4.0   3.3
2021  16.2   9.1   9.4  10.1  10.0   8.9   9.3   8.5   8.7   8.5   8.4
2022  -4.4  -1.5  -1.5  -1.2  -1.0  -0.4   0.0  -0.5  -0.7  -0.8  -1.0
2023  10.6   2.3   2.7   5.4   8.6   7.8   8.4   8.6   8.7   8.5   8.4
2024  26.9  19.4  24.8  23.6  21.4  21.4  20.5  17.5  19.1  18.6  18.5
2025  15.9  13.8  16.8  14.7  13.0  12.8  12.2  10.7   9.8   8.9   6.3
2026  22.0  12.9  11.6  11.3  14.0  14.9  14.7  14.2  13.2  13.0  12.2

IS 2020-24 vs OOS 2025-26 sum % (touch)
     base    t1    t2    t3    t5    t7   t10   t14   t21   t30   t45
y                                                                    
IS   48.8  39.4  45.5  48.5  49.1  41.6  43.6  38.7  40.3  38.8  37.6
OOS  37.9  26.6  28.4  26.1  27.0  27.7  26.9  24.9  23.0  21.9  18.5

sum % by ticker (touch)
     base    t1    t2    t3    t5    t7   t10   t14   t21   t30   t45
tk                                                                   
IWM  21.6  19.1  18.5  18.4  18.6  15.0  15.2  12.5  12.6  12.4   9.2
QQQ  32.6  27.9  32.9  31.2  32.5  29.6  28.4  25.4  25.0  23.8  23.5
SPY  22.5  12.1  15.6  18.1  17.4  17.8  18.7  18.1  17.9  17.4  16.6
XLK  10.0   6.9   6.9   6.9   7.6   7.0   8.2   7.7   7.9   7.1   6.8

split by base outcome (touch sum %): trades where shares fell vs rose
       base    t1    t2    t3    t5    t7   t10   t14   t21   t30   t45
base                                                                   
down  -55.6 -24.4 -21.3 -20.7 -16.2 -14.8 -12.1 -14.0 -14.5 -15.4 -16.6
up    142.3  90.4  95.3  95.2  92.3  84.1  82.6  77.6  77.9  76.1  72.8
```

## Output, end-of-day chains
```
SPY 65 trades 4124831 call quotes
QQQ 60 trades 3364125 call quotes
XLU 42 trades 461677 call quotes
XLP 51 trades 542730 call quotes
XLV 56 trades 739010 call quotes
IWM 52 trades 1985585 call quotes
DIA 65 trades 1339278 call quotes
XLK 53 trades 800318 call quotes
XLF 52 trades 516828 call quotes
XLI 59 trades 710095 call quotes
XLB 57 trades 376990 call quotes
XLE 55 trades 691557 call quotes
EFA 55 trades 565833 call quotes
EEM 42 trades 491990 call quotes
CHAIN=eod  trades 447  tickers 14  median hold 5 cal days
per-trade return %: mean median win% | worst5 sum, best5 sum, sum w/o best5, total sum
       no call   0.41   0.74   69   -40.0   21.6   161.6   183.2
      T1 touch  -0.12   0.31   66   -35.5   19.5   -72.8   -53.3   called  23%  dte 2
        T1 mid   0.40   0.58   80   -33.1   21.3   157.1   178.4
      T2 touch  -0.10   0.34   66   -35.5   21.2   -66.9   -45.7   called  21%  dte 2
        T2 mid   0.42   0.61   81   -33.1   22.4   166.5   189.0
      T3 touch  -0.10   0.34   66   -35.4   19.5   -64.7   -45.3   called  18%  dte 3
        T3 mid   0.42   0.64   81   -33.0   21.3   168.3   189.7
      T5 touch  -0.14   0.33   64   -35.4   19.2   -80.2   -61.0   called  10%  dte 4
        T5 mid   0.41   0.68   81   -33.0   20.3   164.1   184.5
      T7 touch  -0.30   0.19   59   -38.1   10.3  -143.0  -132.6   called   0%  dte 8
        T7 mid   0.37   0.66   81   -30.9   12.0   152.5   164.4
     T10 touch  -0.33   0.15   57   -38.0    9.6  -155.6  -146.0   called   0%  dte 10
       T10 mid   0.37   0.65   82   -28.8   11.9   153.9   165.8
     T14 touch  -0.41   0.05   51   -38.6    9.7  -192.7  -183.0   called   0%  dte 15
       T14 mid   0.39   0.64   82   -30.4   12.8   160.7   173.5
     T21 touch  -0.52  -0.05   49   -43.4    9.8  -242.9  -233.1   called   0%  dte 23
       T21 mid   0.36   0.59   80   -31.4   12.6   147.5   160.1
     T30 touch  -0.66  -0.12   44   -49.0   10.1  -303.2  -293.1   called   0%  dte 30
       T30 mid   0.32   0.57   78   -29.2   11.9   129.4   141.3
     T45 touch  -0.62  -0.14   43   -38.9   10.1  -287.8  -277.7   called   0%  dte 43
       T45 mid   0.44   0.57   78   -27.2   20.9   175.6   196.5

sum of returns % by year (touch fills)
      base    t1    t2    t3    t5    t7   t10   t14   t21    t30   t45
y                                                                      
2020  -5.4   3.1   3.1   3.6   3.5 -11.9 -18.1 -21.6 -31.4  -41.7 -43.8
2021  60.2 -15.7 -15.5 -15.0 -18.2 -37.2 -39.8 -33.8 -49.9  -64.7 -69.5
2022 -15.3 -35.6 -35.6 -35.2 -40.8 -40.8 -40.7 -44.7 -43.8  -50.8 -50.5
2023  26.6 -14.8 -14.7 -12.1 -11.7 -28.1 -27.1 -25.7 -16.4  -35.0 -17.9
2024  29.6 -28.3 -22.3 -23.8 -31.0 -29.0 -31.1 -57.2 -88.2 -100.8 -70.9
2025  34.5  17.9  21.0  18.7  15.4  11.6   9.0   1.0   3.7    3.2  -9.4
2026  52.9  20.0  18.2  18.6  21.9   2.7   1.9  -1.0  -7.2   -3.3 -15.6

IS 2020-24 vs OOS 2025-26 sum % (touch)
     base    t1    t2    t3    t5     t7    t10    t14    t21    t30    t45
y                                                                          
IS   95.8 -91.3 -84.9 -82.5 -98.3 -147.0 -156.9 -183.1 -229.7 -293.0 -252.6
OOS  87.5  38.0  39.2  37.3  37.3   14.3   10.9    0.0   -3.4   -0.1  -25.1

sum % by ticker (touch)
     base    t1    t2    t3    t5    t7   t10   t14   t21   t30   t45
tk                                                                   
DIA  21.0   6.9   6.9   6.9   9.1  11.3  11.8  11.7  10.4  10.0   8.3
EEM  11.9   3.7   4.0   4.0   3.4   4.2  -0.7  -0.7  -4.9 -12.7 -10.4
EFA  10.6  -0.3  -0.3  -0.7  -0.9  -8.5 -11.8 -21.8 -16.8 -26.0 -28.7
IWM  21.6  18.5  17.1  17.4  17.7  16.0  16.1  14.2  13.6  13.7  12.5
QQQ  32.6  27.4  33.2  31.3  33.0  31.4  31.5  28.7  27.4  26.6  24.8
SPY  22.5  10.3  13.2  15.7  16.1  16.7  17.7  17.7  17.1  16.8  16.3
XLB  -7.3 -39.4 -39.4 -39.4 -41.8 -50.0 -52.0 -44.4 -57.4 -49.5 -50.7
XLE  11.7  -7.9  -7.9  -7.9  -8.9 -14.8 -13.0 -23.0 -29.4 -37.5 -36.7
XLF   2.6 -14.5 -14.5 -14.5 -10.2 -20.9 -19.2 -14.5 -17.6 -36.1 -21.3
XLI  16.5 -19.9 -19.9 -19.9 -22.3 -39.2 -40.0 -45.1 -44.3 -44.0 -44.6
XLK  34.3   1.3   1.3   1.3  -1.6  -9.7 -13.7 -15.8 -24.5 -25.7 -28.8
XLP  14.0 -10.7 -10.7 -10.7 -23.3 -26.3 -27.8 -32.9 -40.7 -44.6 -50.8
XLU -14.5 -26.4 -26.4 -26.4 -26.7 -32.1 -32.8 -40.3 -37.0 -45.6 -41.6
XLV   5.7  -2.3  -2.3  -2.3  -4.5 -10.8 -12.1 -17.0 -29.1 -38.4 -26.1

split by base outcome (touch sum %): trades where shares fell vs rose
       base     t1     t2     t3     t5     t7    t10    t14    t21    t30    t45
base                                                                             
down -240.1 -149.1 -145.6 -145.4 -140.9 -143.7 -146.2 -172.3 -206.1 -215.3 -218.9
up    423.3   95.8   99.9  100.1   79.9   11.0    0.2  -10.7  -26.9  -77.9  -58.7
```

# Extension 2026-12-24: out-of-the-money strikes, early assignment, sleeve Sharpe

Same trades. Strikes now at delta 0.50 (at the money), 0.30 and 0.20 (Black-Scholes delta from the entry mid's implied vol,
out-of-the-money strikes only). Early assignment: on the session before an ex-dividend date an ITM call whose ask minus
intrinsic is under the dividend is assigned (shares go at the strike, dividend lost). Sleeve equity: each trade 1/15 of the
sleeve, marked daily (call at its mid, entry at the bid, buy-back at the ask), not compounded. Raw output:
`engine/reports/data/rsi2_atm_call_{1550,eod}.csv`.

## Verdict
Refuted again, softer. At 15:50 quotes (SPY QQQ IWM XLK, 134 trades) a 0.20-delta call expiring in 2-3 days roughly
ties holding (summed 88.9% vs 86.6%, median trade 1.11% vs 1.03%) and lifts sleeve Sharpe a little (0.83 vs 0.76), but its
2025-26 CAGR is lower (1.23% vs 1.28% of the sleeve) and it makes nothing in the down trades worth having. At-the-money
calls cut drawdown (-1.25% vs -1.60%) and raise Sharpe (0.91 at 5 days) only by giving up return (CAGR 0.72% vs 0.80%).
At 16:15 end-of-day quotes (14 ETFs, 442 trades) every variant loses to holding: spreads eat the premium.
Early assignment before dividends: 0 trades at 15:50, at most 2 of 442 at end of day. It does not matter for holds this short.

## 15:50 quotes, per-trade return % (touch fills)
| variant | median | win % | worst 5 | best 5 | sum w/o best 5 | sum | called |
|---|---|---|---|---|---|---|---|
| no call | 1.03 | 72 | -24.7 | 17.3 | 69.3 | 86.6 | |
| delta 0.50, 5 days | 0.74 | 87 | -19.2 | 15.3 | 63.1 | 78.4 | 23% |
| delta 0.50, 30 days | 0.58 | 84 | -13.4 | 9.8 | 50.9 | 60.7 | 0% |
| delta 0.30, 3 days | 1.00 | 81 | -22.5 | 14.1 | 72.2 | 86.3 | 17% |
| delta 0.30, 5 days | 1.01 | 81 | -22.3 | 14.0 | 72.9 | 87.0 | 10% |
| delta 0.20, 2 days | 1.09 | 76 | -23.8 | 14.7 | 73.9 | 88.5 | 15% |
| delta 0.20, 3 days | 1.11 | 77 | -23.6 | 14.3 | 74.6 | 88.9 | 7% |
| delta 0.20, 30 days | 0.89 | 78 | -22.0 | 14.6 | 66.9 | 81.5 | 0% |

## 15:50 quotes, sleeve equity: CAGR % / Sharpe / max drawdown % (all | IS 2020-24 | OOS 2025-26)
| variant | all | IS | OOS |
|---|---|---|---|
| no call | 0.80 / 0.76 / -1.60 | 0.63 / 0.55 / -1.60 | 1.28 / 1.48 / -0.56 |
| delta 0.50, 5 days | 0.72 / 0.91 / -1.25 | 0.65 / 0.76 / -1.25 | 0.93 / 1.51 / -0.38 |
| delta 0.50, 30 days | 0.56 / 0.81 / -1.12 | 0.50 / 0.66 / -1.12 | 0.74 / 1.45 / -0.34 |
| delta 0.30, 5 days | 0.80 / 0.86 / -1.46 | 0.68 / 0.67 / -1.46 | 1.17 / 1.57 / -0.48 |
| delta 0.20, 3 days | 0.82 / 0.83 / -1.53 | 0.67 / 0.63 / -1.53 | 1.23 / 1.55 / -0.52 |
(4 of the 15 ETFs, so CAGR is small in absolute terms; compare across rows.)

## 16:15 end-of-day quotes, 14 ETFs, 442 trades
| variant | median | sum | sleeve CAGR / Sharpe / DD |
|---|---|---|---|
| no call | 0.41 | 182.8 | 1.64 / 0.68 / -4.70 |
| delta 0.50, 5 days | 0.40 | -9.2 | -0.09 / -0.04 / -5.00 |
| delta 0.50, 30 days | -0.11 | -286.3 | -2.95 / -1.38 / -19.79 |
| delta 0.30, 3 days | 0.62 | 120.1 | 1.10 / 0.47 / -4.53 |
| delta 0.20, 3 days | 0.68 | 129.5 | 1.18 / 0.49 / -4.58 |
| delta 0.20, 30 days | 0.30 | -101.5 | -0.99 / -0.40 / -10.01 |

## Not done
15:50 quotes for the other 11 sleeve ETFs: the per-day fetch (`FETCH=1`) was blocked, Theta Terminal answered
"UNAUTHENTICATED: Invalid session ID" (another terminal on the key). Rerun:
`deck-stack exec backend -- env PYTHONPATH=/app CHAIN=1550 FETCH=1 THREADS=1 python -W ignore engine/experiments/rsi2_atm_call.py`.
