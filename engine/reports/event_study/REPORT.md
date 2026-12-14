# Event study (13760 name-days, every 3 sessions from 2020-03-02)

Path-free event study: on every name-day sampled, what each leg would have earned held to a ~30-DTE expiry,
sliced by scenario (regime, trend, DD Independent sign daily and weekly, rolling Sortino sign, RSI of the DD score
against its signal, RSI(14) of price, each daily and weekly; SPY realized vol, IV z, reversal) and calendar (month,
day of month, week of month, option-expiry week) and the stock's move into the entry (1 and 5 sessions, the last night's gap and the entry session's open-to-close: selling
after a drop vs after a rally, alone and inside the EMA50 trend), stock volume (5- over 50-session average; the
day's over its 20-session average), option put/call volume (per name, and SPY's as the market-wide ratio) and open interest (put/call OI ratio; total OI over its 20-session mean) and skew
(~25-delta put IV minus ~25-delta call IV, ~30 DTE). Put/call volume, put/call OI and skew are bucketed in terciles of each
name's own history (descriptive, uses the whole sample). Legs on real closing quotes at the signal day (an upper bound
on fills: the backtest fills a session later):
  put   ~25-delta put sold at the bid, cash-secured, P&L in bp of strike
  call  ~20-delta call sold at the bid against shares, overlay P&L in bp of spot (premium minus upside given up)
  stock raw close to the expiry close, % (no dividends)
Samples with a split before expiry are dropped. t-stats treat samples as independent; they are not (overlapping
holds, names on the same day move together), so read |t| < ~4 as noise.
  deck-stack exec backend -- python -m engine.experiments.event_study --every 3

## regime

| regime | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| bear | 735.00 | 49.61 | 0.78 | 3.22 | 634.00 | -104.22 | 0.62 | -4.47 | 775.00 | 2.47 | 0.57 | 5.20 |
| bull | 281.00 | 44.56 | 0.82 | 2.41 | 242.00 | -240.37 | 0.52 | -4.36 | 293.00 | 4.49 | 0.67 | 5.23 |
| sideways | 1386.00 | 38.22 | 0.77 | 4.00 | 1225.00 | -48.70 | 0.66 | -3.90 | 1474.00 | 1.63 | 0.57 | 5.82 |
| strong_bear | 1932.00 | 68.13 | 0.81 | 8.32 | 1659.00 | -74.18 | 0.62 | -7.25 | 1981.00 | 2.99 | 0.61 | 11.59 |
| strong_bull | 8599.00 | 55.85 | 0.80 | 18.07 | 7754.00 | -46.78 | 0.68 | -8.86 | 9177.00 | 1.97 | 0.58 | 18.73 |

## trend

| trend | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| above50 | 8192.00 | 50.15 | 0.79 | 14.95 | 7230.00 | -54.31 | 0.66 | -9.33 | 8669.00 | 2.03 | 0.58 | 17.79 |
| below50 | 4741.00 | 63.91 | 0.79 | 13.13 | 4284.00 | -64.67 | 0.66 | -9.60 | 5031.00 | 2.39 | 0.59 | 15.71 |

## dd

| dd | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| dd+ | 6801.00 | 56.16 | 0.79 | 14.68 | 5940.00 | -71.73 | 0.65 | -10.28 | 7185.00 | 2.40 | 0.58 | 17.88 |
| dd- | 6132.00 | 54.12 | 0.80 | 13.43 | 5574.00 | -43.71 | 0.68 | -8.20 | 6515.00 | 1.90 | 0.59 | 15.55 |

## dd_w

| dd_w | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| dd+ | 6924.00 | 48.22 | 0.79 | 12.33 | 6026.00 | -62.80 | 0.65 | -10.39 | 7309.00 | 2.08 | 0.58 | 16.79 |
| dd- | 6009.00 | 63.23 | 0.80 | 16.14 | 5488.00 | -53.07 | 0.67 | -8.15 | 6391.00 | 2.26 | 0.60 | 16.71 |

## sortino

| sortino | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| srt+ | 8053.00 | 53.99 | 0.79 | 16.52 | 7103.00 | -59.27 | 0.66 | -9.92 | 8501.00 | 2.16 | 0.58 | 18.56 |
| srt- | 4880.00 | 57.18 | 0.79 | 11.44 | 4411.00 | -56.38 | 0.66 | -8.77 | 5199.00 | 2.17 | 0.59 | 14.72 |

## sortino_w

| sortino_w | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| srt+ | 9258.00 | 48.92 | 0.79 | 14.82 | 8217.00 | -50.91 | 0.67 | -9.41 | 9807.00 | 1.96 | 0.58 | 18.11 |
| srt- | 3675.00 | 71.00 | 0.80 | 13.88 | 3297.00 | -76.23 | 0.64 | -10.05 | 3893.00 | 2.67 | 0.60 | 15.75 |

## srsi

| srsi | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| above sig | 5770.00 | 57.46 | 0.79 | 14.57 | 5129.00 | -75.77 | 0.66 | -9.94 | 6108.00 | 2.43 | 0.59 | 16.94 |
| below sig | 7163.00 | 53.37 | 0.80 | 13.78 | 6385.00 | -44.02 | 0.66 | -8.58 | 7592.00 | 1.94 | 0.58 | 16.57 |

## srsi_w

| srsi_w | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| above sig | 5122.00 | 40.26 | 0.78 | 8.97 | 4547.00 | -45.89 | 0.66 | -7.87 | 5405.00 | 1.74 | 0.58 | 13.04 |
| below sig | 7811.00 | 64.98 | 0.80 | 18.45 | 6967.00 | -66.17 | 0.66 | -10.58 | 8295.00 | 2.43 | 0.59 | 19.80 |

## rsi

| rsi | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| <30 | 307.00 | 97.08 | 0.83 | 4.52 | 279.00 | -64.31 | 0.66 | -2.29 | 328.00 | 4.08 | 0.66 | 5.74 |
| 30-50 | 4784.00 | 62.00 | 0.79 | 13.06 | 4327.00 | -64.42 | 0.66 | -9.38 | 5087.00 | 2.26 | 0.59 | 15.09 |
| 50-70 | 6772.00 | 47.20 | 0.79 | 12.79 | 5974.00 | -51.22 | 0.66 | -8.34 | 7152.00 | 1.89 | 0.58 | 15.44 |
| >70 | 1070.00 | 63.31 | 0.78 | 6.68 | 934.00 | -71.74 | 0.64 | -3.78 | 1133.00 | 2.83 | 0.60 | 8.14 |

## rsi_w

| rsi_w | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| <30 | 86.00 | 197.78 | 0.80 | 7.61 | 86.00 | -241.15 | 0.61 | -2.55 | 93.00 | 8.40 | 0.69 | 5.04 |
| 30-50 | 3852.00 | 58.21 | 0.79 | 10.64 | 3484.00 | -68.64 | 0.65 | -9.56 | 4080.00 | 2.30 | 0.58 | 13.62 |
| 50-70 | 7467.00 | 45.85 | 0.80 | 12.91 | 6646.00 | -49.75 | 0.67 | -8.77 | 7924.00 | 1.82 | 0.59 | 16.33 |
| >70 | 1528.00 | 85.25 | 0.80 | 11.35 | 1298.00 | -61.01 | 0.65 | -3.58 | 1603.00 | 3.12 | 0.58 | 9.51 |

## spy_rv

| spy_rv | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| <12% | 5051.00 | 47.97 | 0.79 | 11.90 | 4654.00 | -41.53 | 0.69 | -5.85 | 5400.00 | 1.68 | 0.57 | 12.51 |
| 12-20% | 5150.00 | 52.05 | 0.80 | 11.97 | 4513.00 | -76.10 | 0.64 | -10.67 | 5430.00 | 2.39 | 0.60 | 16.24 |
| >20% | 2732.00 | 74.47 | 0.80 | 10.56 | 2347.00 | -56.65 | 0.64 | -6.10 | 2870.00 | 2.64 | 0.60 | 12.00 |

## ivz

| ivz | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| <0 | 4663.00 | 30.43 | 0.81 | 6.79 | 4053.00 | -38.73 | 0.67 | -7.09 | 4749.00 | 1.48 | 0.59 | 11.26 |
| 0-1.5 | 3775.00 | 54.47 | 0.83 | 10.71 | 3241.00 | -60.57 | 0.65 | -7.29 | 3841.00 | 2.08 | 0.58 | 12.27 |
| >1.5 | 4314.00 | 81.13 | 0.84 | 16.77 | 3596.00 | -70.20 | 0.65 | -8.36 | 4400.00 | 2.87 | 0.59 | 16.24 |

## reversal

| reversal | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| False | 12662.00 | 54.88 | 0.79 | 19.58 | 11290.00 | -58.11 | 0.66 | -12.99 | 13416.00 | 2.14 | 0.59 | 23.25 |
| True | 271.00 | 69.98 | 0.83 | 3.53 | 224.00 | -60.66 | 0.62 | -1.87 | 284.00 | 3.10 | 0.62 | 4.59 |

## move1

| move1 | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| down>1% | 2966.00 | 68.77 | 0.80 | 10.35 | 2658.00 | -64.08 | 0.67 | -6.01 | 3140.00 | 2.66 | 0.60 | 12.08 |
| flat | 6580.00 | 48.63 | 0.80 | 15.16 | 5847.00 | -42.67 | 0.66 | -8.68 | 6982.00 | 1.78 | 0.59 | 17.27 |
| up>1% | 3387.00 | 56.05 | 0.79 | 8.91 | 3009.00 | -83.04 | 0.66 | -8.01 | 3578.00 | 2.46 | 0.57 | 11.73 |

## gap

| gap | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| gap down>0.5% | 2904.00 | 48.86 | 0.78 | 6.65 | 2581.00 | -52.88 | 0.67 | -5.22 | 3052.00 | 2.05 | 0.57 | 9.29 |
| flat | 6505.00 | 45.55 | 0.80 | 13.95 | 5804.00 | -42.76 | 0.66 | -9.29 | 6931.00 | 1.75 | 0.59 | 17.10 |
| gap up>0.5% | 3524.00 | 78.21 | 0.80 | 14.15 | 3129.00 | -91.09 | 0.65 | -8.22 | 3717.00 | 3.01 | 0.59 | 14.44 |

## day_move

| day_move | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| down>0.5% | 4117.00 | 70.33 | 0.80 | 13.49 | 3676.00 | -72.36 | 0.65 | -8.36 | 4371.00 | 2.74 | 0.59 | 15.46 |
| flat | 4445.00 | 49.33 | 0.80 | 13.16 | 3962.00 | -41.71 | 0.66 | -6.97 | 4716.00 | 1.76 | 0.59 | 14.12 |
| up>0.5% | 4371.00 | 46.90 | 0.78 | 8.75 | 3876.00 | -61.52 | 0.67 | -7.43 | 4613.00 | 2.03 | 0.58 | 11.90 |

## move5

| move5 | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| down>3% | 2256.00 | 82.72 | 0.80 | 10.29 | 2060.00 | -65.67 | 0.68 | -5.89 | 2398.00 | 2.94 | 0.60 | 11.41 |
| flat | 7756.00 | 44.10 | 0.79 | 14.19 | 6885.00 | -38.22 | 0.66 | -8.70 | 8226.00 | 1.63 | 0.59 | 17.14 |
| up>3% | 2921.00 | 63.38 | 0.79 | 9.56 | 2569.00 | -105.59 | 0.65 | -7.99 | 3076.00 | 2.98 | 0.58 | 12.20 |

## trend_move5

| trend_move5 | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| above50 down>3% | 578.00 | 82.18 | 0.81 | 5.14 | 508.00 | -50.74 | 0.68 | -2.15 | 605.00 | 3.05 | 0.59 | 5.40 |
| above50 flat | 5173.00 | 41.89 | 0.79 | 11.46 | 4589.00 | -31.66 | 0.67 | -5.88 | 5492.00 | 1.49 | 0.59 | 13.34 |
| above50 up>3% | 2441.00 | 60.08 | 0.79 | 8.32 | 2133.00 | -103.88 | 0.64 | -6.98 | 2572.00 | 2.93 | 0.57 | 10.90 |
| below50 down>3% | 1678.00 | 82.91 | 0.80 | 8.91 | 1552.00 | -70.56 | 0.67 | -5.59 | 1793.00 | 2.90 | 0.60 | 10.11 |
| below50 flat | 2583.00 | 48.54 | 0.79 | 8.38 | 2296.00 | -51.34 | 0.65 | -6.78 | 2734.00 | 1.90 | 0.58 | 10.76 |
| below50 up>3% | 480.00 | 80.16 | 0.78 | 4.82 | 436.00 | -113.96 | 0.66 | -4.12 | 504.00 | 3.26 | 0.59 | 5.53 |

## spy_move5

| spy_move5 | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| down>2% | 1836.00 | 70.70 | 0.80 | 8.57 | 1615.00 | -60.75 | 0.65 | -5.24 | 1937.00 | 2.68 | 0.61 | 10.12 |
| flat | 8869.00 | 48.52 | 0.79 | 14.57 | 7929.00 | -57.34 | 0.67 | -10.91 | 9406.00 | 2.00 | 0.58 | 18.48 |
| up>2% | 2228.00 | 68.98 | 0.81 | 11.29 | 1970.00 | -59.37 | 0.65 | -5.13 | 2357.00 | 2.39 | 0.61 | 10.91 |

## vol_trend

| vol_trend | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| falling<0.8 | 2946.00 | 55.99 | 0.81 | 10.03 | 2615.00 | -77.27 | 0.65 | -8.19 | 3095.00 | 2.58 | 0.60 | 13.30 |
| steady | 7690.00 | 47.88 | 0.79 | 13.11 | 6821.00 | -54.62 | 0.66 | -9.56 | 8152.00 | 1.91 | 0.58 | 16.41 |
| rising>1.2 | 2297.00 | 78.65 | 0.80 | 11.99 | 2078.00 | -45.75 | 0.68 | -4.35 | 2453.00 | 2.47 | 0.61 | 11.02 |

## vol_day

| vol_day | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| light<0.7 | 1956.00 | 67.50 | 0.81 | 11.22 | 1755.00 | -70.33 | 0.66 | -6.42 | 2068.00 | 2.75 | 0.61 | 11.97 |
| normal | 10064.00 | 50.89 | 0.79 | 15.79 | 8933.00 | -52.87 | 0.66 | -11.28 | 10644.00 | 1.99 | 0.58 | 19.59 |
| heavy>1.5 | 913.00 | 76.32 | 0.79 | 7.09 | 826.00 | -89.51 | 0.66 | -3.38 | 988.00 | 2.78 | 0.61 | 6.70 |

## pc_volume

| pc_volume | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| call-heavy | 4243.00 | 46.88 | 0.78 | 9.74 | 3832.00 | -38.54 | 0.68 | -5.06 | 4548.00 | 1.68 | 0.57 | 11.07 |
| mid | 4318.00 | 58.59 | 0.80 | 12.58 | 3855.00 | -54.80 | 0.66 | -7.51 | 4565.00 | 2.15 | 0.60 | 14.05 |
| put-heavy | 4372.00 | 59.91 | 0.80 | 12.13 | 3827.00 | -81.21 | 0.64 | -10.05 | 4587.00 | 2.65 | 0.60 | 15.72 |

## spy_pc

| spy_pc | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| call-heavy | 4412.00 | 36.24 | 0.78 | 7.73 | 3938.00 | -35.86 | 0.67 | -6.05 | 4681.00 | 1.35 | 0.56 | 9.28 |
| mid | 4259.00 | 64.88 | 0.80 | 13.80 | 3862.00 | -76.69 | 0.66 | -9.15 | 4516.00 | 2.65 | 0.61 | 16.80 |
| put-heavy | 4246.00 | 66.59 | 0.81 | 13.36 | 3693.00 | -63.11 | 0.65 | -7.34 | 4479.00 | 2.55 | 0.60 | 14.98 |

## pc_oi

| pc_oi | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| call-heavy | 4260.00 | 64.56 | 0.79 | 14.55 | 3872.00 | -67.76 | 0.66 | -7.94 | 4540.00 | 2.63 | 0.60 | 15.81 |
| mid | 4305.00 | 56.96 | 0.80 | 11.58 | 3857.00 | -47.61 | 0.67 | -7.50 | 4571.00 | 2.00 | 0.59 | 13.71 |
| put-heavy | 4366.00 | 44.42 | 0.79 | 8.83 | 3783.00 | -59.17 | 0.65 | -7.41 | 4586.00 | 1.86 | 0.58 | 11.56 |

## oi_trend

| oi_trend | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| falling<0.9 | 3122.00 | 44.45 | 0.78 | 7.59 | 2780.00 | -52.38 | 0.66 | -6.09 | 3319.00 | 2.12 | 0.60 | 11.46 |
| steady | 6415.00 | 56.13 | 0.80 | 14.68 | 5776.00 | -60.01 | 0.66 | -10.56 | 6790.00 | 2.09 | 0.58 | 16.57 |
| rising>1.1 | 3387.00 | 63.41 | 0.80 | 11.45 | 2949.00 | -60.31 | 0.66 | -5.76 | 3578.00 | 2.35 | 0.58 | 12.46 |

## skew

| skew | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| flat | 3625.00 | 54.88 | 0.84 | 11.82 | 3433.00 | -36.56 | 0.76 | -4.82 | 3625.00 | 1.97 | 0.58 | 12.02 |
| mid | 3656.00 | 48.20 | 0.84 | 9.55 | 3469.00 | -50.21 | 0.74 | -7.39 | 3656.00 | 1.92 | 0.59 | 11.84 |
| steep | 3662.00 | 62.13 | 0.84 | 10.25 | 3461.00 | -85.79 | 0.72 | -9.66 | 3662.00 | 2.55 | 0.59 | 12.94 |

## month

| month | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 939.00 | 66.04 | 0.81 | 6.66 | 849.00 | -78.15 | 0.65 | -4.85 | 1010.00 | 2.65 | 0.61 | 7.82 |
| 2 | 861.00 | -40.37 | 0.66 | -3.20 | 754.00 | 2.30 | 0.70 | 0.24 | 910.00 | -1.40 | 0.42 | -4.46 |
| 3 | 1057.00 | 23.44 | 0.76 | 1.97 | 930.00 | -51.44 | 0.64 | -3.58 | 1118.00 | 1.66 | 0.58 | 4.78 |
| 4 | 1098.00 | 73.19 | 0.83 | 6.40 | 920.00 | -152.18 | 0.59 | -6.56 | 1154.00 | 3.88 | 0.62 | 9.69 |
| 5 | 1065.00 | 83.28 | 0.81 | 10.87 | 933.00 | -83.93 | 0.62 | -5.62 | 1129.00 | 3.07 | 0.61 | 10.04 |
| 6 | 1094.00 | 84.82 | 0.85 | 10.50 | 971.00 | -50.69 | 0.62 | -4.04 | 1167.00 | 2.89 | 0.67 | 10.73 |
| 7 | 1093.00 | 94.56 | 0.83 | 11.70 | 994.00 | -21.23 | 0.69 | -2.15 | 1154.00 | 3.09 | 0.67 | 11.70 |
| 8 | 1222.00 | 31.81 | 0.75 | 3.98 | 1097.00 | -8.08 | 0.73 | -0.50 | 1294.00 | 0.26 | 0.48 | 0.94 |
| 9 | 1134.00 | 37.72 | 0.75 | 4.27 | 1049.00 | -48.79 | 0.72 | -2.67 | 1219.00 | 1.37 | 0.53 | 4.41 |
| 10 | 1287.00 | 55.27 | 0.84 | 4.96 | 1144.00 | -111.04 | 0.61 | -7.03 | 1341.00 | 3.58 | 0.65 | 11.08 |
| 11 | 1082.00 | 72.07 | 0.81 | 10.11 | 952.00 | -62.38 | 0.66 | -4.73 | 1136.00 | 1.87 | 0.56 | 6.80 |
| 12 | 1001.00 | 65.79 | 0.81 | 7.83 | 921.00 | -24.05 | 0.70 | -2.19 | 1068.00 | 2.37 | 0.60 | 7.79 |

## dom

| dom | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1-5 | 1947.00 | 42.42 | 0.78 | 5.47 | 1675.00 | -96.77 | 0.62 | -6.82 | 2074.00 | 2.18 | 0.57 | 8.55 |
| 6-10 | 2096.00 | 60.77 | 0.81 | 8.89 | 1821.00 | -53.38 | 0.64 | -4.83 | 2204.00 | 2.25 | 0.60 | 9.80 |
| 11-15 | 2123.00 | 68.43 | 0.81 | 10.21 | 1873.00 | -66.50 | 0.66 | -5.05 | 2253.00 | 2.28 | 0.58 | 9.99 |
| 16-20 | 2566.00 | 60.68 | 0.80 | 10.50 | 2399.00 | -38.49 | 0.70 | -5.05 | 2695.00 | 2.10 | 0.59 | 10.77 |
| 21-25 | 2131.00 | 41.92 | 0.78 | 5.94 | 1924.00 | -35.69 | 0.68 | -4.04 | 2260.00 | 1.69 | 0.59 | 8.10 |
| 26-31 | 2070.00 | 54.85 | 0.78 | 7.92 | 1822.00 | -68.52 | 0.64 | -6.24 | 2214.00 | 2.48 | 0.59 | 10.73 |

## wom

| wom | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1st | 2860.00 | 45.01 | 0.79 | 6.92 | 2471.00 | -74.85 | 0.63 | -7.21 | 3034.00 | 2.11 | 0.58 | 10.39 |
| 2nd | 2827.00 | 66.16 | 0.81 | 11.59 | 2450.00 | -70.39 | 0.64 | -6.01 | 2987.00 | 2.32 | 0.58 | 11.32 |
| 3rd | 3399.00 | 59.63 | 0.80 | 11.76 | 3176.00 | -41.07 | 0.71 | -5.88 | 3581.00 | 2.08 | 0.59 | 12.31 |
| 4th+ | 3847.00 | 50.79 | 0.78 | 9.97 | 3417.00 | -53.22 | 0.65 | -7.25 | 4098.00 | 2.15 | 0.59 | 13.27 |

## opex_week

| opex_week | put_bp n | put_bp mean | put_bp win | put_bp t | call_bp n | call_bp mean | call_bp win | call_bp t | stock_pct n | stock_pct mean | stock_pct win | stock_pct t |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| False | 9644.00 | 49.28 | 0.79 | 14.89 | 8505.00 | -56.78 | 0.65 | -11.26 | 10217.00 | 2.06 | 0.58 | 19.45 |
| True | 3289.00 | 72.54 | 0.81 | 14.57 | 3009.00 | -62.07 | 0.68 | -6.76 | 3483.00 | 2.47 | 0.59 | 13.67 |
