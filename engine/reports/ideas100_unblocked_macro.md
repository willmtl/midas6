# Blocked ideas 65, 69, 74, 77, 82, 94, 97, 100 after the free-data fetch

Data: free fetch 2026-12-26 (Treasury DTS and TIC, EIA weekly, ICI flows, LA/Long Beach ports, Dow membership, EODHD CPI consensus, chain_eod).
Sleeves are funded from the live stack while active (no margin); compare with the stack at 44.90 / 2.36, OOS 42.52 / 2.17.

| idea | verdict | why |
|---|---|---|
| 65 Dogs of the Dow | REFUTED | beats DIA in 3 of 7 years (2022, 2025, 2026), loses 2020, 2021, 2023, 2024 by 4-14 points |
| 69 tax-refund season | REFUTED | IWM / ARKK / XRT alone negative in-sample; every sleeve lowers the stack |
| 74 port imports -> XRT | REFUTED | imports yoy > 0 at 15%: 44.11 / 2.39 but OOS 39.93 / 2.16 (below stack) |
| 77 QQQ option volume spike | REFUTED | volume z tercile order of the put P&L tail flips between halves; call share flips too |
| 82 gasoline demand -> refiners / XLY | REFUTED | VLO / MPC negative in-sample, positive OOS (flip); XLY lowers the stack |
| 94 ICI equity outflow streaks | REFUTED | QQQ sleeve lowers the stack; stack gates lose to constant-exposure controls |
| 97 CPI surprise | WEAK LEAD (not adopted) | core CPI below consensus -> VNQ next 5 days: median +1.90% IS (n 11, hit 64%), +1.02% OOS (n 12, hit 75%). Too few events for a sleeve; components still blocked (no consensus) |
| 100 TIC foreign Treasury buying | REFUTED | TLT / IEF alone negative in-sample; sleeves cut CAGR without lifting Sharpe |


```

Unblocked macro ideas (free data fetched 2026-12-26)
variant                                         CAGR  Shrp   MaxDD | IS CAGR Shrp | OOS CAGR Shrp  MaxDD | drop top 10 days Sharpe
stack (baseline)                               44.90  2.36  -10.98 | IS  46.77  2.53 | OOS  42.52  2.17   -9.19 | -top10  2.05
  69 heavy refund weeks -> IWM: active 20% of days
69 heavy refund weeks -> IWM alone (bills when off)   -2.96 -0.10  -35.69 | IS  -7.27 -0.30 | OOS   2.94  0.31  -18.94 | -top10 -0.72
69 heavy refund weeks -> IWM w0.15             41.72  2.24  -10.98 | IS  43.18  2.37 | OOS  39.84  2.09   -9.19 | -top10  1.92
69 heavy refund weeks -> IWM w0.3              38.53  2.08  -10.98 | IS  39.58  2.15 | OOS  37.18  1.99   -9.80 | -top10  1.74
  69 heavy refund weeks -> ARKK: active 20% of days
69 heavy refund weeks -> ARKK alone (bills when off)   -6.13 -0.12  -55.70 | IS -11.88 -0.30 | OOS   1.88  0.19  -32.10 | -top10 -0.72
69 heavy refund weeks -> ARKK w0.15            41.33  2.18  -10.98 | IS  42.50  2.30 | OOS  39.82  2.03   -9.19 | -top10  1.85
69 heavy refund weeks -> ARKK w0.3             37.66  1.91  -12.57 | IS  38.12  1.96 | OOS  37.07  1.85  -12.57 | -top10  1.56
  69 heavy refund weeks -> XRT: active 20% of days
69 heavy refund weeks -> XRT alone (bills when off)   -2.98 -0.09  -34.19 | IS  -4.64 -0.13 | OOS  -0.80 -0.01  -20.07 | -top10 -0.73
69 heavy refund weeks -> XRT w0.15             41.75  2.25  -10.98 | IS  43.83  2.40 | OOS  39.10  2.07   -9.19 | -top10  1.93
69 heavy refund weeks -> XRT w0.3              38.58  2.09  -10.98 | IS  40.84  2.20 | OOS  35.71  1.95   -9.47 | -top10  1.75
  69 IWM next 10d after heavy-refund day IS: n  192 med   0.30 mean  -0.52 p10  -6.87 p90   6.56 hit   54%
  69 IWM next 10d after heavy-refund day OOS: n  146 med   0.66 mean   0.46 p10  -6.02 p90   6.15 hit   57%
  69 XRT next 10d after heavy-refund day IS: n  192 med   0.04 mean   0.07 p10  -7.54 p90  10.69 hit   50%
  69 XRT next 10d after heavy-refund day OOS: n  146 med  -0.01 mean  -0.35 p10  -6.34 p90   5.75 hit   50%
  100 TIC series: agcy_net, agcy_pur, agcy_sale, corp_net, corp_pur, corp_sale, eqty_net, eqty_pur, eqty_sale, fbond_pur, fbond_sale, for_lt_agcy_net
  100 TIC foreign buying turning up (3m) -> TLT: active 51% of days
100 TIC foreign buying turning up (3m) -> TLT alone (bills when off)   -1.27 -0.03  -35.55 | IS  -3.72 -0.17 | OOS   2.00  0.27  -14.46 | -top10 -0.57
100 TIC foreign buying turning up (3m) -> TLT w0.15   39.59  2.31  -10.98 | IS  40.54  2.49 | OOS  38.38  2.12   -8.01 | -top10  2.00
100 TIC foreign buying turning up (3m) -> TLT w0.3   34.37  2.18  -10.98 | IS  34.44  2.33 | OOS  34.29  2.03   -7.58 | -top10  1.87
  100 TIC net purchases > 0 -> IEF: active 76% of days
100 TIC net purchases > 0 -> IEF alone (bills when off)   -2.19 -0.29  -24.10 | IS  -3.83 -0.46 | OOS  -0.03  0.02   -8.04 | -top10 -0.73
100 TIC net purchases > 0 -> IEF w0.15         38.34  2.36   -9.52 | IS  39.95  2.52 | OOS  36.27  2.18   -7.66 | -top10  2.05
100 TIC net purchases > 0 -> IEF w0.3          31.98  2.34   -8.05 | IS  33.38  2.46 | OOS  30.20  2.18   -6.46 | -top10  2.03
  74 port loaded imports yoy > 0 -> XRT: active 56% of days
74 port loaded imports yoy > 0 -> XRT alone (bills when off)   13.14  0.67  -31.11 | IS  14.99  0.70 | OOS  10.79  0.63  -26.33 | -top10  0.23
74 port loaded imports yoy > 0 -> XRT w0.15    44.11  2.39  -10.03 | IS  47.42  2.57 | OOS  39.93  2.16   -8.79 | -top10  2.08
74 port loaded imports yoy > 0 -> XRT w0.3     43.14  2.30  -10.81 | IS  47.87  2.48 | OOS  37.25  2.07  -10.81 | -top10  1.98
  74 port imports yoy rising (3m) -> XRT: active 51% of days
74 port imports yoy rising (3m) -> XRT alone (bills when off)    4.88  0.33  -41.65 | IS   5.55  0.34 | OOS   4.02  0.34  -13.68 | -top10 -0.09
74 port imports yoy rising (3m) -> XRT w0.15   42.03  2.29  -10.03 | IS  43.94  2.42 | OOS  39.59  2.14   -8.79 | -top10  1.97
74 port imports yoy rising (3m) -> XRT w0.3    39.05  2.12   -9.46 | IS  40.95  2.16 | OOS  36.63  2.06   -8.87 | -top10  1.78
  82 gasoline demand 4w yoy > 0 -> XLY: active 45% of days
82 gasoline demand 4w yoy > 0 -> XLY alone (bills when off)    4.18  0.33  -27.70 | IS   3.00  0.25 | OOS   5.74  0.48  -15.86 | -top10 -0.10
82 gasoline demand 4w yoy > 0 -> XLY w0.15     43.37  2.32  -10.01 | IS  45.06  2.45 | OOS  41.22  2.16   -8.45 | -top10  2.01
82 gasoline demand 4w yoy > 0 -> XLY w0.3      41.78  2.23   -9.26 | IS  43.28  2.32 | OOS  39.86  2.12   -7.96 | -top10  1.90
  82 gasoline demand 4w yoy > 0 -> VLO: active 45% of days
82 gasoline demand 4w yoy > 0 -> VLO alone (bills when off)    8.64  0.43  -49.38 | IS  -3.42  0.06 | OOS  26.53  1.13  -27.84 | -top10 -0.03
82 gasoline demand 4w yoy > 0 -> VLO w0.15     44.85  2.36   -9.81 | IS  44.36  2.36 | OOS  45.50  2.36   -9.01 | -top10  2.05
82 gasoline demand 4w yoy > 0 -> VLO w0.3      44.52  2.20  -15.97 | IS  41.66  2.04 | OOS  48.31  2.43  -10.59 | -top10  1.87
  82 gasoline demand 4w yoy > 0 -> MPC: active 45% of days
82 gasoline demand 4w yoy > 0 -> MPC alone (bills when off)    9.19  0.45  -63.78 | IS  -8.07 -0.07 | OOS  36.46  1.49  -28.87 | -top10 -0.00
82 gasoline demand 4w yoy > 0 -> MPC w0.15     45.02  2.36  -11.11 | IS  43.42  2.31 | OOS  47.12  2.43   -9.42 | -top10  2.05
82 gasoline demand 4w yoy > 0 -> MPC w0.3      44.84  2.20  -22.88 | IS  39.79  1.94 | OOS  51.65  2.57  -11.50 | -top10  1.87
  82 gasoline demand 4w yoy rising -> XLY: active 52% of days
82 gasoline demand 4w yoy rising -> XLY alone (bills when off)    3.27  0.27  -27.70 | IS   0.17  0.12 | OOS   7.44  0.59  -12.66 | -top10 -0.14
82 gasoline demand 4w yoy rising -> XLY w0.15   42.24  2.28  -10.88 | IS  43.89  2.42 | OOS  40.12  2.11   -8.45 | -top10  1.96
82 gasoline demand 4w yoy rising -> XLY w0.3   39.52  2.13  -10.78 | IS  40.95  2.23 | OOS  37.69  2.02   -8.02 | -top10  1.80
  94 series: bond_muni, bond_taxable, bond_total, commodity, equity_domestic, equity_total, equity_world, hybrid, total
  94 ICI domestic equity outflows 2 months -> QQQ: active 62% of days
94 ICI domestic equity outflows 2 months -> QQQ alone (bills when off)   13.72  0.71  -35.62 | IS  20.53  0.83 | OOS   5.46  0.55  -12.07 | -top10  0.28
94 ICI domestic equity outflows 2 months -> QQQ w0.15   42.57  2.29  -10.48 | IS  43.31  2.42 | OOS  41.63  2.14   -9.19 | -top10  1.97
94 ICI domestic equity outflows 2 months -> QQQ w0.3   40.15  2.14   -9.99 | IS  39.73  2.17 | OOS  40.70  2.10   -9.19 | -top10  1.80
94 ICI equity inflow month (off->0.5)          26.88  2.10   -9.19 | IS  23.12  2.68 | OOS  31.94  1.90   -9.19 | -top10  1.78
  control: stack x0.64 constant                28.56  2.46   -7.10 | IS  29.10  2.59 | OOS  27.85  2.31   -5.84 | -top10  2.16
94 ICI equity inflow month (off->1, on->1.5)   49.36  2.15  -13.97 | IS  47.27  2.54 | OOS  52.12  1.90  -13.97 | -top10  1.83
  control: stack x1.14 constant                51.39  2.33  -12.47 | IS  53.86  2.50 | OOS  48.25  2.12  -10.49 | -top10  2.01
94 ICI equity inflow month inverted (off->1, on->1.5)   63.14  2.34  -14.30 | IS  72.51  2.44 | OOS  51.77  2.21   -9.24 | -top10  2.03
  97 Inflation Rate below consensus -> XHB 5d IS: n    8 med   2.37 mean   2.01 p10  -2.74 p90   5.49 hit   75%
  97 Inflation Rate below consensus -> XHB 5d OOS: n    9 med  -0.93 mean  -0.65 p10  -4.84 p90   2.14 hit   11%
  97 Inflation Rate above consensus -> XHB 5d IS: n   19 med  -2.32 mean  -1.28 p10  -6.46 p90   3.90 hit   47%
  97 Inflation Rate above consensus -> XHB 5d OOS: n    8 med  -1.83 mean  -1.30 p10  -5.16 p90   2.98 hit   25%
  97 Inflation Rate below consensus -> VNQ 5d IS: n    8 med   0.03 mean   0.36 p10  -2.10 p90   3.13 hit   50%
  97 Inflation Rate below consensus -> VNQ 5d OOS: n    9 med   0.85 mean   0.95 p10  -1.74 p90   2.67 hit   78%
  97 Inflation Rate above consensus -> VNQ 5d IS: n   19 med   0.11 mean  -0.56 p10  -4.04 p90   2.17 hit   58%
  97 Inflation Rate above consensus -> VNQ 5d OOS: n    8 med  -0.04 mean  -0.76 p10  -4.75 p90   2.83 hit   50%
  97 Inflation Rate below consensus -> XRT 5d IS: n    8 med  -0.06 mean   0.13 p10  -3.42 p90   3.85 hit   50%
  97 Inflation Rate below consensus -> XRT 5d OOS: n    9 med  -1.32 mean  -0.59 p10  -4.47 p90   3.26 hit   44%
  97 Inflation Rate above consensus -> XRT 5d IS: n   19 med   0.24 mean  -0.80 p10  -6.75 p90   3.80 hit   53%
  97 Inflation Rate above consensus -> XRT 5d OOS: n    8 med  -0.84 mean  -0.70 p10  -3.97 p90   2.57 hit   38%
  97 Inflation Rate below consensus -> QQQ 5d IS: n    8 med   1.01 mean   1.10 p10  -3.64 p90   5.86 hit   75%
  97 Inflation Rate below consensus -> QQQ 5d OOS: n    9 med   0.62 mean  -0.28 p10  -4.31 p90   2.58 hit   56%
  97 Inflation Rate above consensus -> QQQ 5d IS: n   19 med   0.53 mean  -0.22 p10  -5.28 p90   4.33 hit   53%
  97 Inflation Rate above consensus -> QQQ 5d OOS: n    8 med   0.32 mean   0.34 p10  -2.54 p90   3.10 hit   50%
  97 Core Inflation Rate below consensus -> XHB 5d IS: n   11 med   3.85 mean   3.14 p10  -2.68 p90   7.51 hit   73%
  97 Core Inflation Rate below consensus -> XHB 5d OOS: n   12 med  -1.32 mean  -0.50 p10  -4.72 p90   2.86 hit   25%
  97 Core Inflation Rate above consensus -> XHB 5d IS: n   18 med  -0.96 mean  -1.25 p10  -6.53 p90   3.48 hit   50%
  97 Core Inflation Rate above consensus -> XHB 5d OOS: n   10 med  -0.92 mean  -0.74 p10  -5.22 p90   2.96 hit   50%
  97 Core Inflation Rate below consensus -> VNQ 5d IS: n   11 med   1.90 mean   1.62 p10  -1.39 p90   5.00 hit   64%
  97 Core Inflation Rate below consensus -> VNQ 5d OOS: n   12 med   1.02 mean   0.98 p10  -1.17 p90   2.48 hit   75%
  97 Core Inflation Rate above consensus -> VNQ 5d IS: n   18 med  -0.15 mean  -0.72 p10  -4.38 p90   2.15 hit   50%
  97 Core Inflation Rate above consensus -> VNQ 5d OOS: n   10 med  -0.27 mean  -0.82 p10  -2.93 p90   1.44 hit   40%
  97 Core Inflation Rate below consensus -> XRT 5d IS: n   11 med   1.42 mean   1.97 p10  -4.29 p90   7.66 hit   73%
  97 Core Inflation Rate below consensus -> XRT 5d OOS: n   12 med  -0.25 mean  -0.18 p10  -4.33 p90   2.62 hit   50%
  97 Core Inflation Rate above consensus -> XRT 5d IS: n   18 med  -0.83 mean  -0.97 p10  -6.76 p90   3.87 hit   44%
  97 Core Inflation Rate above consensus -> XRT 5d OOS: n   10 med  -0.57 mean  -0.03 p10  -3.62 p90   4.14 hit   40%
  97 Core Inflation Rate below consensus -> QQQ 5d IS: n   11 med   1.58 mean   1.69 p10  -2.82 p90   4.79 hit   73%
  97 Core Inflation Rate below consensus -> QQQ 5d OOS: n   12 med   1.03 mean   0.33 p10  -4.10 p90   3.62 hit   58%
  97 Core Inflation Rate above consensus -> QQQ 5d IS: n   18 med   0.59 mean  -0.06 p10  -5.41 p90   4.40 hit   56%
  97 Core Inflation Rate above consensus -> QQQ 5d OOS: n   10 med  -0.75 mean  -0.53 p10  -2.68 p90   2.29 hit   40%
  65 Dogs of the Dow total return by year:
       dogs    DIA  members_with_data
year                                 
2020 -12.68   7.26                 30
2021  14.10  18.81                 30
2022  -1.76  -8.80                 30
2023   9.74  13.74                 30
2024  -0.67  12.90                 30
2025  16.82  12.94                 29
2026  15.47   3.44                 29
  77 volume z tercile -> weekly put ret IS: low: n 66 med 0.33 p5 -1.55 worst -2.35  mid: n 67 med 0.40 p5 -1.05 worst -2.09  high: n 55 med 0.44 p5 -0.10 worst -4.25
  77 volume z tercile -> weekly put ret OOS: low: n 46 med 0.28 p5 -0.67 worst -6.40  mid: n 44 med 0.31 p5 -1.33 worst -6.72  high: n 57 med 0.38 p5 -1.57 worst -3.54
  77 call share tercile -> weekly put ret IS: low: n 106 med 0.41 p5 -1.06 worst -7.30  mid: n 64 med 0.35 p5 -1.50 worst -4.25  high: n 31 med 0.43 p5 0.22 worst -0.71
  77 call share tercile -> weekly put ret OOS: low: n 10 med 0.29 p5 0.25 worst 0.23  mid: n 52 med 0.28 p5 -1.05 worst -6.40  high: n 85 med 0.33 p5 -1.91 worst -6.72
```
