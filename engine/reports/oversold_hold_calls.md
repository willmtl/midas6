# Covered calls on the RSI(14) < 30 oversold hold (2026-12-24)

Script: `engine/experiments/oversold_hold_calls.py` (15:50 chains, touch = sell bid / buy ask, mid = both at mid).
Episodes and names follow `wheel_combo_rsi30.py`: QQQ RSI(14) < 30 at a close, hold the 3 lowest own-RSI(14) names in the
point-in-time top 10 by market cap that are in the hand-kept Nasdaq-100 set, fixed for the episode, until the first close
with QQQ RSI(14) >= 30. One call per 100 shares sold at entry (delta 0.50 / 0.30 / 0.20, expiration nearest 1-30 days),
bought back with the shares at exit or settled at intrinsic on expiry (in the money = called away).
`engine/.cache/top10_pit.json` was rebuilt here with `engine/experiments/top10_pit.py` (13 episodes vs 12 in the 2026-12-20 log:
data now runs to 2026-12-23). No name lacked a 15:50 chain (MU never picked; TSLA never picked).

## Verdict
Dead. No strike or expiration helps. Every name-trade in this hold rose (39 / 39, median +3.4%, median hold 1 session),
because the exit is by construction a QQQ rebound close: the call only caps the rebound that is the whole point of the hold.
Call P&L sum (7-day, touch): delta 0.50 -100.7%, delta 0.30 -58.6%, delta 0.20 -38.9% of entry, summed over 39 trades;
per episode the call never wins at 14/30 days and wins at most 1 in 3 episodes elsewhere. Losses concentrate in the big
rebounds (2026-11-20 -11.7, 2025-04-04 -7.3, 2026-03-27 -4.1 at delta 0.50), which are the episodes that carry the hold.
The only cell near zero (delta 0.20, 1-3 days: median +0.1, win 58-67%) still sums negative in-sample and overall.
OOS 2025-26 is worse than IS for every variant. Caveat: 13 episodes, 39 trades.

## Full output
```
13 episodes, 39 name-trades, names ['AAPL', 'AMZN', 'AVGO', 'GOOGL', 'META', 'MSFT', 'NVDA']
name-trades with a 15:50 entry chain 39, skipped 0: 
median hold 1 sessions; episodes:
  2020-02-27..2020-03-02 GOOGL AAPL AVGO
  2020-03-12..2020-03-13 GOOGL AMZN MSFT
  2021-10-04..2021-10-05 AMZN AAPL NVDA
  2022-01-21..2022-01-28 AMZN AVGO GOOGL
  2022-09-23..2022-09-28 MSFT GOOGL NVDA
  2022-09-30..2022-10-03 AVGO AAPL MSFT
  2024-04-19..2024-04-22 MSFT NVDA AVGO
  2025-03-10..2025-03-12 AMZN META MSFT
  2025-03-13..2025-03-14 AAPL AMZN GOOGL
  2025-04-04..2025-04-09 AAPL META AMZN
  2026-03-27..2026-03-31 MSFT META GOOGL
  2026-11-05..2026-11-06 NVDA GOOGL AVGO
  2026-11-20..2026-11-23 NVDA GOOGL META

PER TRADE, return %: n median win% worst best sum sum-without-best (each variant vs no call on its own trades)
               no call   18   2.51  100    0.74  14.22    71.2    57.0
  delta 0.50  1d touch   18   1.65  100    0.34   5.74    35.0    29.3   called  61%  dte 1
    delta 0.50  1d mid   18   1.75  100    0.50   5.77    37.0    31.2
               no call   24   3.70  100    0.74  31.48   133.0   101.5
  delta 0.50  2d touch   24   1.89  100    0.34   5.74    53.0    47.3   called  67%  dte 2
    delta 0.50  2d mid   24   1.98  100    0.50   5.77    55.2    49.4
               no call   24   3.70  100    0.74  31.48   133.0   101.5
  delta 0.50  3d touch   24   1.76  100    0.34   5.74    50.9    45.1   called  54%  dte 3
    delta 0.50  3d mid   24   1.88  100    0.50   5.77    53.3    47.5
               no call   39   3.37  100    0.46  31.48   194.8   163.3
  delta 0.50  5d touch   39   1.71  100    0.12  10.84    93.6    82.8   called   8%  dte 7
    delta 0.50  5d mid   39   1.95  100    0.18  11.84   103.2    91.3
               no call   39   3.37  100    0.46  31.48   194.8   163.3
  delta 0.50  7d touch   39   1.78  100    0.12  10.84    94.1    83.2   called   8%  dte 7
    delta 0.50  7d mid   39   1.95  100    0.18  11.84   103.9    92.1
               no call   39   3.37  100    0.46  31.48   194.8   163.3
  delta 0.50 14d touch   39   1.92  100    0.12  10.37    94.1    83.7   called   0%  dte 14
    delta 0.50 14d mid   39   2.09  100    0.18  12.19   105.7    93.5
               no call   39   3.37  100    0.46  31.48   194.8   163.3
  delta 0.50 30d touch   39   1.79  100    0.12  10.08    92.5    82.4   called   0%  dte 28
    delta 0.50 30d mid   39   1.93  100    0.20  12.10   106.2    94.1
               no call   18   2.51  100    0.74  14.22    71.2    57.0
  delta 0.30  1d touch   18   2.10  100    0.77  10.12    59.9    49.8   called  33%  dte 1
    delta 0.30  1d mid   18   2.11  100    0.85  10.13    61.0    50.9
               no call   24   3.70  100    0.74  31.48   133.0   101.5
  delta 0.30  2d touch   24   3.36  100    0.77  10.12    87.3    77.2   called  42%  dte 2
    delta 0.30  2d mid   24   3.40  100    0.85  10.13    88.7    78.6
               no call   24   3.70  100    0.74  31.48   133.0   101.5
  delta 0.30  3d touch   24   2.89  100    0.77  10.12    86.0    75.9   called  42%  dte 3
    delta 0.30  3d mid   24   2.94  100    0.85  10.13    87.4    77.3
               no call   39   3.37  100    0.46  31.48   194.8   163.3
  delta 0.30  5d touch   39   2.52  100    0.29  12.92   136.1   123.1   called   3%  dte 7
    delta 0.30  5d mid   39   2.63  100    0.32  13.32   140.6   127.3
               no call   39   3.37  100    0.46  31.48   194.8   163.3
  delta 0.30  7d touch   39   2.52  100    0.29  12.92   136.2   123.3   called   3%  dte 7
    delta 0.30  7d mid   39   2.55  100    0.32  13.32   140.9   127.6
               no call   39   3.37  100    0.46  31.48   194.8   163.3
  delta 0.30 14d touch   39   2.46  100    0.29  13.28   137.9   124.6   called   0%  dte 14
    delta 0.30 14d mid   39   2.56  100    0.34  13.64   144.1   130.5
               no call   39   3.37  100    0.46  31.48   194.8   163.3
  delta 0.30 30d touch   39   2.52  100    0.36  14.51   138.1   123.6   called   0%  dte 28
    delta 0.30 30d mid   39   2.61  100    0.40  14.73   146.3   131.6
               no call   18   2.51  100    0.74  14.22    71.2    57.0
  delta 0.20  1d touch   18   2.44  100    0.90   9.60    63.3    53.7   called  28%  dte 1
    delta 0.20  1d mid   18   2.46  100    0.94   9.61    64.0    54.4
               no call   24   3.70  100    0.74  31.48   133.0   101.5
  delta 0.20  2d touch   24   3.71  100    0.90  10.15   101.7    91.5   called  33%  dte 2
    delta 0.20  2d mid   24   3.73  100    0.94  10.16   102.6    92.4
               no call   24   3.70  100    0.74  31.48   133.0   101.5
  delta 0.20  3d touch   24   3.71  100    0.90  10.15   101.1    91.0   called  33%  dte 3
    delta 0.20  3d mid   24   3.73  100    0.94  10.16   102.0    91.9
               no call   39   3.37  100    0.46  31.48   194.8   163.3
  delta 0.20  5d touch   39   2.82  100    0.37  13.59   155.7   142.1   called   3%  dte 7
    delta 0.20  5d mid   39   2.84  100    0.40  13.88   158.9   145.1
               no call   39   3.37  100    0.46  31.48   194.8   163.3
  delta 0.20  7d touch   39   2.79  100    0.37  13.72   155.9   142.1   called   3%  dte 7
    delta 0.20  7d mid   39   2.83  100    0.40  13.90   159.1   145.2
               no call   39   3.37  100    0.46  31.48   194.8   163.3
  delta 0.20 14d touch   39   2.76  100    0.38  15.56   156.1   140.5   called   0%  dte 14
    delta 0.20 14d mid   39   2.84  100    0.42  15.84   160.7   144.9
               no call   39   3.37  100    0.46  31.48   194.8   163.3
  delta 0.20 30d touch   39   2.81  100    0.42  17.89   158.4   140.5   called   0%  dte 28
    delta 0.20 30d mid   39   2.95  100    0.45  18.07   164.1   146.0

CALL P&L ONLY (variant minus no call, % of entry): n median win% worst best sum sum-without-best
  delta 0.50  1d touch   18  -0.90   22  -10.27   2.03   -36.2   -38.2
    delta 0.50  1d mid   18  -0.88   22   -9.66   2.09   -34.2   -36.3
  delta 0.50  2d touch   24  -1.35   21  -26.29   2.03   -80.0   -82.0
    delta 0.50  2d mid   24  -1.27   21  -26.23   2.09   -77.8   -79.8
  delta 0.50  3d touch   24  -1.43   21  -26.29   1.72   -82.1   -83.8
    delta 0.50  3d mid   24  -1.31   21  -26.23   1.75   -79.7   -81.4
  delta 0.50  5d touch   39  -1.19   13  -26.29   1.66  -101.2  -102.9
    delta 0.50  5d mid   39  -1.03   13  -25.47   1.72   -91.6   -93.4
  delta 0.50  7d touch   39  -1.19   10  -26.25   1.66  -100.7  -102.4
    delta 0.50  7d mid   39  -1.03   13  -24.97   1.72   -90.9   -92.6
  delta 0.50 14d touch   39  -1.44    3  -24.46   0.98  -100.7  -101.7
    delta 0.50 14d mid   39  -1.13   13  -23.94   1.27   -89.1   -90.4
  delta 0.50 30d touch   39  -1.55    5  -23.38   0.72  -102.3  -103.0
    delta 0.50 30d mid   39  -1.13    5  -23.02   0.89   -88.6   -89.5
  delta 0.30  1d touch   18  -0.04   50   -7.23   0.94   -11.3   -12.3
    delta 0.30  1d mid   18  -0.04   50   -6.86   0.97   -10.2   -11.1
  delta 0.30  2d touch   24  -0.12   46  -23.58   0.94   -45.6   -46.6
    delta 0.30  2d mid   24  -0.11   46  -23.55   0.97   -44.3   -45.2
  delta 0.30  3d touch   24  -0.12   42  -23.58   0.87   -47.0   -47.9
    delta 0.30  3d mid   24  -0.11   42  -23.55   0.88   -45.5   -46.4
  delta 0.30  5d touch   39  -0.49   21  -21.15   1.17   -58.8   -59.9
    delta 0.30  5d mid   39  -0.45   23  -20.87   1.18   -54.2   -55.4
  delta 0.30  7d touch   39  -0.53   21  -20.67   1.17   -58.6   -59.7
    delta 0.30  7d mid   39  -0.45   23  -20.19   1.18   -53.9   -55.1
  delta 0.30 14d touch   39  -0.63    8  -18.76   0.77   -56.9   -57.7
    delta 0.30 14d mid   39  -0.40   15  -18.52   0.96   -50.7   -51.6
  delta 0.30 30d touch   39  -0.72    8  -16.97   0.61   -56.7   -57.3
    delta 0.30 30d mid   39  -0.42   10  -16.75   0.71   -48.5   -49.2
  delta 0.20  1d touch   18   0.10   61   -5.68   0.52    -7.9    -8.5
    delta 0.20  1d mid   18   0.11   61   -5.52   0.55    -7.2    -7.7
  delta 0.20  2d touch   24   0.10   58  -21.33   0.52   -31.3   -31.8
    delta 0.20  2d mid   24   0.11   58  -21.32   0.55   -30.4   -31.0
  delta 0.20  3d touch   24   0.06   58  -21.33   0.53   -31.9   -32.4
    delta 0.20  3d mid   24   0.08   58  -21.32   0.57   -31.0   -31.5
  delta 0.20  5d touch   39  -0.14   31  -18.35   0.59   -39.1   -39.7
    delta 0.20  5d mid   39  -0.09   41  -18.18   0.68   -35.9   -36.5
  delta 0.20  7d touch   39  -0.16   28  -17.76   0.59   -38.9   -39.5
    delta 0.20  7d mid   39  -0.11   38  -17.59   0.68   -35.7   -36.4
  delta 0.20 14d touch   39  -0.24   15  -15.92   0.54   -38.7   -39.3
    delta 0.20 14d mid   39  -0.12   26  -15.64   0.68   -34.1   -34.8
  delta 0.20 30d touch   39  -0.34   10  -13.59   0.42   -36.4   -36.9
    delta 0.20 30d mid   39  -0.24   21  -13.42   0.55   -30.7   -31.3

PER EPISODE CALL P&L (equal weight, %): n median win% worst best sum sum-without-best | IS 2020-24 sum, OOS 2025-26 sum
  delta 0.50  1d touch    6  -1.16   17   -6.70   0.78   -12.1   -12.8 |  -11.1   -0.9
    delta 0.50  1d mid    6  -1.10   17   -6.35   0.84   -11.4   -12.2 |  -10.6   -0.8
  delta 0.50  2d touch    8  -2.22   12  -11.50   0.78   -26.7   -27.4 |  -11.1  -15.5
    delta 0.50  2d mid    8  -2.14   12  -11.44   0.84   -25.9   -26.8 |  -10.6  -15.3
  delta 0.50  3d touch    8  -2.22   12  -11.50   0.08   -27.4   -27.4 |  -11.1  -16.2
    delta 0.50  3d mid    8  -2.14   12  -11.44   0.19   -26.6   -26.8 |  -10.6  -15.9
  delta 0.50  5d touch   13  -1.39    8  -11.87   0.08   -33.7   -33.8 |   -8.9  -24.9
    delta 0.50  5d mid   13  -1.29    8  -11.19   0.19   -30.5   -30.7 |   -7.4  -23.2
  delta 0.50  7d touch   13  -1.39    0  -11.74  -0.07   -33.6   -33.5 |   -8.9  -24.7
    delta 0.50  7d mid   13  -1.29    8  -10.93   0.07   -30.3   -30.4 |   -7.4  -22.9
  delta 0.50 14d touch   13  -1.32    0  -10.88  -0.60   -33.6   -33.0 |   -9.8  -23.7
    delta 0.50 14d mid   13  -1.23    0  -10.41  -0.14   -29.7   -29.6 |   -7.7  -22.0
  delta 0.50 30d touch   13  -1.39    0  -10.38  -0.51   -34.1   -33.6 |  -11.0  -23.1
    delta 0.50 30d mid   13  -1.09    0  -10.00  -0.21   -29.5   -29.3 |   -8.4  -21.2
  delta 0.30  1d touch    6  -0.07   33   -4.47   0.82    -3.8    -4.6 |   -4.5    0.7
    delta 0.30  1d mid    6  -0.04   50   -4.24   0.84    -3.4    -4.2 |   -4.2    0.8
  delta 0.30  2d touch    8  -0.45   25   -9.60   0.82   -15.2   -16.0 |   -4.5  -10.8
    delta 0.30  2d mid    8  -0.41   38   -9.54   0.84   -14.8   -15.6 |   -4.2  -10.6
  delta 0.30  3d touch    8  -0.45   25   -9.60   0.78   -15.7   -16.4 |   -4.5  -11.2
    delta 0.30  3d mid    8  -0.41   38   -9.54   0.81   -15.2   -16.0 |   -4.2  -11.0
  delta 0.30  5d touch   13  -0.71   23   -8.78   0.36   -19.6   -19.9 |   -3.2  -16.4
    delta 0.30  5d mid   13  -0.52   23   -8.57   0.44   -18.1   -18.5 |   -2.4  -15.7
  delta 0.30  7d touch   13  -0.71   23   -8.50   0.29   -19.5   -19.8 |   -3.2  -16.3
    delta 0.30  7d mid   13  -0.52   23   -8.27   0.44   -18.0   -18.4 |   -2.4  -15.6
  delta 0.30 14d touch   13  -0.67    0   -7.85  -0.18   -19.0   -18.8 |   -4.0  -15.0
    delta 0.30 14d mid   13  -0.33   15   -7.60   0.10   -16.9   -17.0 |   -2.8  -14.0
  delta 0.30 30d touch   13  -0.68    0   -7.07  -0.11   -18.9   -18.8 |   -5.0  -13.9
    delta 0.30 30d mid   13  -0.42    8   -6.89   0.08   -16.2   -16.2 |   -3.3  -12.9
  delta 0.20  1d touch    6   0.08   67   -3.22   0.48    -2.6    -3.1 |   -3.3    0.6
    delta 0.20  1d mid    6   0.09   67   -3.07   0.51    -2.4    -2.9 |   -3.1    0.7
  delta 0.20  2d touch    8   0.08   62   -8.09   0.48   -10.4   -10.9 |   -3.3   -7.1
    delta 0.20  2d mid    8   0.09   62   -8.07   0.51   -10.1   -10.6 |   -3.1   -7.1
  delta 0.20  3d touch    8   0.08   62   -8.09   0.38   -10.6   -11.0 |   -3.3   -7.3
    delta 0.20  3d mid    8   0.09   62   -8.07   0.40   -10.3   -10.7 |   -3.1   -7.2
  delta 0.20  5d touch   13  -0.34   31   -7.14   0.53   -13.0   -13.6 |   -1.0  -12.0
    delta 0.20  5d mid   13  -0.11   31   -7.03   0.65   -12.0   -12.6 |   -0.4  -11.6
  delta 0.20  7d touch   13  -0.34   31   -7.02   0.53   -13.0   -13.5 |   -1.0  -12.0
    delta 0.20  7d mid   13  -0.11   31   -6.90   0.65   -11.9   -12.6 |   -0.4  -11.5
  delta 0.20 14d touch   13  -0.33    0   -6.34  -0.02   -12.9   -12.9 |   -1.8  -11.1
    delta 0.20 14d mid   13  -0.08   31   -6.17   0.23   -11.4   -11.6 |   -0.8  -10.5
  delta 0.20 30d touch   13  -0.42    0   -5.48  -0.01   -12.1   -12.1 |   -2.6   -9.5
    delta 0.20 30d mid   13  -0.14   15   -5.35   0.15   -10.2   -10.4 |   -1.4   -8.8

PER EPISODE no-call basket %, and call P&L % at touch for delta 0.50 / 0.30 / 0.20, expiration 7d
            no call  d0.50 7d  d0.30 7d  d0.20 7d
d0                                               
2020-02-27     6.23     -2.13     -0.89     -0.34
2020-03-12     9.97     -2.17     -0.89     -0.40
2021-10-04     2.01     -1.44     -0.77     -0.44
2022-01-21     2.76     -0.20      0.29      0.53
2022-09-23     1.47     -0.47      0.13      0.21
2022-09-30     3.11     -1.39     -0.71     -0.45
2024-04-19     2.15     -1.05     -0.38     -0.12
2025-03-10     2.22     -0.82     -0.13      0.07
2025-03-13     1.86     -0.71     -0.27     -0.05
2025-04-04    11.12     -7.26     -4.59     -3.25
2026-03-27     5.80     -4.12     -2.84     -1.83
2026-11-05     1.43     -0.07      0.03      0.11
2026-11-20    14.79    -11.74     -8.50     -7.02

split by stock outcome (touch call P&L sum %, 7d): trades where shares fell vs rose
      d0.50  d0.30  d0.20
base                     
up   -100.7  -58.6  -38.9
```
