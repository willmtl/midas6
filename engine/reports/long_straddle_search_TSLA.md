Can a long straddle reach Sharpe 3? Search over conditioned entries on an index ETF (TK, default QQQ), ThetaData NBBO at
15:50 ET (QUOTE rule). Every session d: ATM straddle (strike nearest the parity-implied spot of the nearest expiry), expiry
nearest the target DTE (7 / 30) that outlives the exit; bought at d's ask, sold at the bid h sessions later (h = 1 / 5 / 10).
Unhedged, and delta-hedged at each 15:50 with the underlying at the parity spot (BS delta from the legs' mid IVs; shortcut:
stock spread not charged, ~0.01% of spot per rebalance, small vs option spreads).
Signals known at d (quantiles expanding over the past only, 250 obs warm-up):
  cheap    straddle IV / HAR-RV forecast bottom 20%; IV / RV20 bottom 20%; IV 252d rank bottom 20%
  rich     same, top 20% (the mirror, to see the sign)
  regime   VIX / VIX3M > 1 (backwardation); VIX 5d change top 20%; |1d return| top 10% (shock day)
  combo    cheap IV/HAR and |1d return| top 20% (cheap vol right after a move); corr break (20d corr with QQQ minus its 252d median < -0.3)
  events   single names: earnings reaction inside the hold; 1..3 sessions after a reaction; corr break without earnings
Book: non-overlapping blocks of h sessions; a block holds one straddle when its signal is on at the block start, else
cash. Sharpe = mean / sd of block returns * sqrt(252 / h), median over the h block offsets; premium sizing cancels out.
Halves 2021..2023 | 2024+; pass = Sharpe >= 3 in both halves. Tails per trade (q10 / q50 / q90, mean without the top 5%).
  cd backend && deck-stack exec backend -- env PYTHONPATH=/app CHAIN_DIR=/app/engine/.cache/chain_src TK=QQQ timeout 3h python -m engine.experiments.long_straddle_search
```
TSLA 15:50 NBBO, 1503 sessions; Sharpe annualized on h-session blocks (cash when off); pass (Sharpe >= 3 both halves): 0 of 168
  tk  dte  h                          signal    leg    sh1  n1    sh2  n2     sh    n    q10    q50    q90   mean   trim  pass
TSLA   30 10                    rich IV/RV20    raw   0.62  10   0.82   4   0.64   14 -0.321 -0.026 +1.362 +0.280 +0.128 False
TSLA    7 10                    rich IV/RV20    raw   0.63  10   0.41   4   0.53   14 -0.543 -0.024 +1.655 +0.318 +0.122 False
TSLA    7  1     1-3 sessions after earnings    raw   0.52  36   0.52  24   0.52   60 -0.166 -0.050 +0.249 +0.065 -0.021 False
TSLA    7  1     1-3 sessions after earnings hedged   0.47  36   0.40  24   0.45   60 -0.169 -0.066 +0.208 +0.054 -0.030 False
TSLA   30  5                    rich IV/RV20    raw   0.30  24   0.52  14   0.41   38 -0.230 -0.078 +0.474 +0.066 -0.009 False
TSLA   30 10                   cheap IV/RV20    raw   0.28   7   0.39  10   0.38   17 -0.332 -0.082 +0.937 +0.087 +0.004 False
TSLA    7  5                    rich IV/RV20    raw   0.46  27   0.21  17   0.38   44 -0.505 -0.085 +0.892 +0.077 -0.033 False
TSLA    7 10            earnings inside hold    raw   0.47  12  -0.26   8   0.37   20 -0.629 -0.121 +1.216 +0.156 -0.004 False
TSLA   30 10            earnings inside hold    raw   0.49  12  -0.23   8   0.35   20 -0.423 -0.127 +0.862 +0.119 -0.007 False
TSLA    7  5            earnings inside hold    raw   0.35  12   0.41   8   0.28   20 -0.599 -0.106 +1.242 +0.129 +0.023 False
TSLA   30 10                     rich IV/HAR    raw   0.22   2   0.30  30   0.28   32 -0.349 -0.143 +0.748 +0.056 -0.029 False
TSLA   30 10                   cheap IV/RV20 hedged  -0.19   7   0.62  10   0.27   17 -0.184 +0.004 +0.278 +0.028 +0.001 False
TSLA    7 10                     rich IV/HAR    raw   0.16   2   0.17  29   0.26   31 -0.564 -0.147 +0.864 +0.061 -0.048 False
TSLA    7  5            earnings inside hold hedged  -0.16  12   0.52   8   0.24   20 -0.395 +0.002 +0.442 +0.054 -0.020 False
TSLA    7 10                             all    raw   0.13  73   0.31  49   0.23  122 -0.594 -0.180 +0.918 +0.038 -0.088 False
TSLA    7 10                   cheap IV/RV20 hedged  -0.04  10   0.46  11   0.22   21 -0.268 -0.021 +0.409 +0.034 -0.011 False
TSLA   30 10                   cheap IV rank    raw   0.34  30   0.01  14   0.22   44 -0.340 -0.139 +0.704 +0.055 -0.055 False
TSLA    7 10                   cheap IV rank    raw   0.37  30   0.06  14   0.20   44 -0.576 -0.190 +1.175 +0.087 -0.080 False
TSLA   30  5            earnings inside hold    raw   0.15  12   0.30   8   0.20   20 -0.288 -0.120 +0.601 +0.058 -0.014 False
TSLA    7 10                    cheap IV/HAR    raw   0.42  11  -0.55   4   0.19   15 -0.515 -0.093 +1.195 +0.121 +0.000 False
TSLA   30  5                     rich IV/HAR    raw   0.45   6   0.10  61   0.19   67 -0.221 -0.087 +0.390 +0.014 -0.042 False
TSLA    7 10               VIX backwardation hedged  -0.47   3   0.45   4   0.16    7 -0.282 -0.049 +0.307 +0.037 -0.026 False
TSLA   30 10       cheap IV/HAR + |r| top20% hedged   0.39   1  -0.71   1   0.16    2 -0.187 -0.093 +0.231 -0.008 -0.043 False
TSLA    7  5                   cheap IV/RV20 hedged  -0.03  18   0.37  27   0.16   45 -0.282 -0.061 +0.508 +0.019 -0.033 False
TSLA   30  5                   cheap IV/RV20    raw  -0.10  19   0.30  24   0.15   43 -0.194 -0.077 +0.351 +0.017 -0.038 False
TSLA   30 10                             all    raw   0.11  71   0.21  49   0.15  120 -0.351 -0.143 +0.577 +0.024 -0.068 False
TSLA   30 10                     rich IV/HAR hedged  -0.47   2   0.24  30   0.12   32 -0.210 -0.057 +0.281 +0.009 -0.026 False
TSLA   30  5            earnings inside hold hedged  -0.11  12   0.42   8   0.12   20 -0.212 -0.054 +0.230 +0.021 -0.023 False
TSLA    7 10                   cheap IV/RV20    raw   0.07  10   0.19  11   0.12   21 -0.581 -0.153 +1.041 +0.043 -0.067 False
TSLA    7 10     1-3 sessions after earnings hedged  -0.52   6   0.29   3   0.12    9 -0.287 -0.118 +0.413 +0.006 -0.046 False
TSLA   30 10     1-3 sessions after earnings hedged  -0.34   6   0.44   3   0.11    9 -0.231 -0.086 +0.335 +0.007 -0.042 False
TSLA    7 10                     rich IV/HAR hedged  -0.57   2   0.23  29   0.10   31 -0.341 -0.088 +0.462 +0.006 -0.047 False
TSLA    7  5               VIX backwardation hedged   0.09   5   0.40   9   0.10   14 -0.272 -0.064 +0.558 +0.060 -0.004 False
TSLA   30 10                    rich IV/RV20 hedged  -0.07  10   0.35   4   0.10   14 -0.256 -0.061 +0.270 +0.008 -0.046 False
TSLA    7  5     1-3 sessions after earnings    raw   0.18  10  -0.80   6   0.06   16 -0.413 -0.123 +0.940 +0.035 -0.057 False
TSLA    7 10                    cheap IV/HAR hedged  -0.12  11   0.57   4   0.06   15 -0.295 -0.060 +0.366 +0.015 -0.034 False
TSLA    7  5                    cheap IV/HAR hedged  -0.04  17   0.18   8   0.06   25 -0.302 -0.074 +0.482 +0.005 -0.044 False
TSLA    7  5                    rich IV/RV20 hedged  -0.26  27   0.38  17   0.05   44 -0.341 -0.056 +0.379 +0.011 -0.057 False
TSLA    7 10       cheap IV/HAR + |r| top20%    raw   0.39   1  -0.71   0   0.04    1 -0.480 -0.065 +0.304 -0.053 -0.106 False
TSLA   30 10               VIX backwardation hedged  -0.57   3   0.18   4   0.04    7 -0.217 -0.073 +0.253 -0.014 -0.040 False
TSLA    7 10       cheap IV/HAR + |r| top20% hedged  -0.27   1   0.00   0   0.03    1 -0.283 -0.096 +0.390 +0.047 -0.037 False
TSLA   30  1     1-3 sessions after earnings    raw  -0.02  36   0.10  24   0.02   60 -0.094 -0.041 +0.088 +0.001 -0.033 False
TSLA    7  5                     rich IV/HAR    raw   0.24   8  -0.11  52   0.02   60 -0.476 -0.200 +0.868 +0.005 -0.096 False
TSLA   30  1     1-3 sessions after earnings hedged  -0.06  36   0.14  24   0.02   60 -0.088 -0.043 +0.056 +0.001 -0.033 False
TSLA    7  1            earnings inside hold hedged  -0.63  12   0.50   8   0.01   20 -0.354 -0.021 +0.251 +0.001 -0.063 False
TSLA   30  5     1-3 sessions after earnings    raw  -0.04  10  -0.96   6  -0.00   16 -0.204 -0.076 +0.268 +0.012 -0.051 False
TSLA    7  5                   cheap IV/RV20    raw  -0.03  18   0.17  27  -0.01   45 -0.497 -0.171 +0.712 -0.005 -0.099 False
TSLA    7  5                   cheap IV rank    raw  -0.13  59   0.11  31  -0.02   90 -0.510 -0.203 +0.704 -0.009 -0.120 False
TSLA   30  5                     rich IV/HAR hedged  -0.19   6   0.00  61  -0.02   67 -0.149 -0.052 +0.230 -0.004 -0.031 False
TSLA    7  1            earnings inside hold    raw  -0.70  12   0.48   8  -0.03   20 -0.370 -0.022 +0.231 -0.006 -0.073 False
TSLA   30  5                   cheap IV/RV20 hedged  -0.54  19   0.38  24  -0.04   43 -0.163 -0.030 +0.166 -0.001 -0.025 False
TSLA   30 10                    cheap IV/HAR    raw   0.18   9  -0.90   5  -0.06   14 -0.309 -0.140 +0.549 +0.008 -0.068 False
TSLA   30 10            earnings inside hold hedged  -0.43  12   0.27   8  -0.06   20 -0.283 -0.087 +0.288 -0.016 -0.064 False
TSLA   30  5               VIX backwardation    raw  -0.95   5   0.34   9  -0.06   14 -0.241 -0.125 +0.289 -0.010 -0.095 False
TSLA   30  5               VIX backwardation hedged  -0.72   5   0.18   9  -0.09   14 -0.200 -0.080 +0.277 -0.004 -0.032 False
TSLA   30  5     1-3 sessions after earnings hedged  -0.31  10   0.31   6  -0.10   16 -0.193 -0.052 +0.252 +0.005 -0.035 False
TSLA    7  1       cheap IV/HAR + |r| top20%    raw  -0.11   6  -0.10   2  -0.10    8 -0.099 -0.075 +0.133 -0.010 -0.046 False
TSLA    7 10            earnings inside hold hedged  -0.40  12   0.18   8  -0.12   20 -0.412 -0.089 +0.370 -0.018 -0.076 False
TSLA    7  5                             all    raw  -0.32 149   0.05  99  -0.12  248 -0.502 -0.185 +0.721 -0.005 -0.100 False
TSLA    7  1                   cheap IV/RV20    raw  -0.22  93  -0.04 134  -0.12  227 -0.155 -0.064 +0.183 -0.004 -0.043 False
TSLA    7 10                     VIX 5d jump    raw  -0.02  14  -0.17   9  -0.13   23 -0.573 -0.126 +0.619 +0.007 -0.102 False
TSLA    7 10                    rich IV/RV20 hedged  -0.13  10  -0.03   4  -0.13   14 -0.377 -0.089 +0.337 -0.031 -0.098 False
TSLA    7  1       cheap IV/HAR + |r| top20% hedged  -0.11   6  -0.27   2  -0.14    8 -0.101 -0.078 +0.123 -0.013 -0.055 False
TSLA    7  5               VIX backwardation    raw  -0.58   5   0.43   9  -0.14   14 -0.556 -0.241 +0.570 -0.011 -0.152 False
TSLA   30  1            earnings inside hold hedged  -0.84  12   0.33   8  -0.14   20 -0.151 -0.057 +0.114 -0.012 -0.045 False
TSLA   30  5                    rich IV/RV20 hedged  -0.37  24   0.42  14  -0.14   38 -0.183 -0.061 +0.200 -0.006 -0.043 False
TSLA   30  1            earnings inside hold    raw  -0.96  12   0.43   8  -0.15   20 -0.172 -0.092 +0.114 -0.015 -0.052 False
TSLA    7  5       cheap IV/HAR + |r| top20% hedged   0.07   1  -0.71   1  -0.16    2 -0.257 -0.080 +0.361 +0.005 -0.079 False
TSLA    7  5                     rich IV/HAR hedged  -0.76   8  -0.07  52  -0.16   60 -0.316 -0.085 +0.373 -0.004 -0.065 False
TSLA    7 10     1-3 sessions after earnings    raw  -0.10   6  -0.51   3  -0.19    9 -0.510 -0.216 +0.715 +0.016 -0.116 False
TSLA    7  5                    cheap IV/HAR    raw  -0.66  17  -0.32   8  -0.19   25 -0.490 -0.199 +0.570 -0.052 -0.131 False
TSLA    7  5     1-3 sessions after earnings hedged  -0.48  10   0.14   6  -0.20   16 -0.351 -0.088 +0.388 -0.000 -0.059 False
TSLA    7  1                   cheap IV/RV20 hedged  -0.28  93  -0.18 134  -0.22  227 -0.150 -0.069 +0.193 -0.007 -0.043 False
TSLA   30 10     1-3 sessions after earnings    raw  -0.10   6  -0.71   3  -0.22    9 -0.339 -0.192 +0.440 +0.005 -0.102 False
TSLA    7 10                     VIX 5d jump hedged  -0.74  14   0.31   9  -0.23   23 -0.315 -0.077 +0.319 -0.020 -0.061 False
TSLA    7  5                     VIX 5d jump hedged  -0.69  26  -0.07  18  -0.27   44 -0.334 -0.075 +0.364 -0.024 -0.067 False
TSLA   30 10                    cheap IV/HAR hedged  -0.45   9   0.18   5  -0.28   14 -0.200 -0.044 +0.185 -0.016 -0.041 False
TSLA    7  5            shock day |r| top10%    raw  -0.45   8  -0.31   6  -0.29   14 -0.500 -0.309 +0.717 -0.092 -0.166 False
TSLA   30  5                    cheap IV/HAR hedged  -0.48  17  -0.27   7  -0.31   24 -0.135 -0.041 +0.129 -0.017 -0.031 False
TSLA    7  1               VIX backwardation    raw  -1.71  17   0.17  38  -0.35   55 -0.213 -0.076 +0.168 -0.024 -0.066 False
TSLA    7  1                    rich IV/RV20    raw  -0.68 137   0.26  82  -0.35  219 -0.169 -0.055 +0.149 -0.013 -0.053 False
TSLA    7  5                     VIX 5d jump    raw  -0.60  26  -0.48  18  -0.36   44 -0.529 -0.210 +0.453 -0.092 -0.174 False
TSLA   30 10                     VIX 5d jump    raw  -0.26  14  -0.40   9  -0.38   23 -0.362 -0.135 +0.343 -0.021 -0.097 False
TSLA    7 10            shock day |r| top10%    raw  -0.35   5  -0.35   3  -0.39    8 -0.669 -0.185 +0.495 -0.087 -0.170 False
TSLA   30 10            shock day |r| top10% hedged  -0.57   4  -0.61   3  -0.39    7 -0.228 -0.086 +0.246 -0.037 -0.064 False
TSLA    7  1               VIX backwardation hedged  -1.72  17   0.13  38  -0.39   55 -0.222 -0.076 +0.200 -0.026 -0.066 False
TSLA    7 10            shock day |r| top10% hedged  -0.58   5  -0.40   3  -0.39    8 -0.354 -0.133 +0.318 -0.049 -0.103 False
TSLA   30  5                    cheap IV/HAR    raw  -0.39  17  -1.16   7  -0.41   24 -0.169 -0.096 +0.194 -0.040 -0.068 False
TSLA    7  1                    rich IV/RV20 hedged  -0.78 137   0.30  82  -0.42  219 -0.173 -0.055 +0.142 -0.015 -0.053 False
TSLA   30 10       cheap IV/HAR + |r| top20%    raw  -0.33   1  -0.71   1  -0.45    2 -0.359 -0.120 +0.204 -0.117 -0.149 False
TSLA   30  5       cheap IV/HAR + |r| top20%    raw  -0.58   1  -0.99   0  -0.45    1 -0.198 -0.105 +0.203 -0.046 -0.095 False
TSLA   30 10                     VIX 5d jump hedged  -0.78  14   0.13   9  -0.45   23 -0.235 -0.068 +0.227 -0.030 -0.053 False
TSLA    7 10               VIX backwardation    raw  -0.58   3  -0.20   4  -0.45    7 -0.572 -0.046 +0.619 +0.055 -0.066 False
TSLA   30  5                   cheap IV rank    raw  -0.30  63  -0.90  27  -0.46   90 -0.202 -0.095 +0.226 -0.018 -0.065 False
TSLA    7  5 corr break, no earnings in hold    raw  -0.14  16  -1.27  15  -0.52   31 -0.530 -0.175 +0.523 -0.092 -0.164 False
TSLA   30  1       cheap IV/HAR + |r| top20%    raw  -0.34   8  -0.86   2  -0.54   10 -0.077 -0.022 +0.034 -0.017 -0.024 False
TSLA   30 10                   cheap IV rank hedged  -0.48  30  -0.77  14  -0.54   44 -0.250 -0.095 +0.174 -0.046 -0.082 False
TSLA    7  1                     rich IV/HAR    raw  -1.28  43  -0.56 259  -0.55  302 -0.160 -0.055 +0.170 -0.014 -0.049 False
TSLA   30 10            shock day |r| top10%    raw  -0.54   4  -0.67   3  -0.55    7 -0.367 -0.145 +0.304 -0.059 -0.119 False
TSLA   30  5            shock day |r| top10% hedged  -0.54   7  -1.27   6  -0.55   13 -0.185 -0.087 +0.146 -0.055 -0.079 False
TSLA   30 10               VIX backwardation    raw  -0.58   3  -0.31   4  -0.55    7 -0.348 -0.088 +0.311 +0.008 -0.085 False
TSLA    7 10                   cheap IV rank hedged  -0.79  30  -0.20  14  -0.57   44 -0.334 -0.127 +0.278 -0.056 -0.111 False
TSLA   30  5            shock day |r| top10%    raw  -0.72   7  -0.83   6  -0.58   13 -0.225 -0.130 +0.226 -0.062 -0.098 False
TSLA    7  5       cheap IV/HAR + |r| top20%    raw  -0.80   1  -0.71   1  -0.60    2 -0.505 -0.240 +0.073 -0.187 -0.309 False
TSLA    7  5                   cheap IV rank hedged  -0.86  59  -0.21  31  -0.61   90 -0.343 -0.109 +0.351 -0.045 -0.094 False
TSLA    7  5                             all hedged  -1.29 149   0.08  99  -0.62  248 -0.338 -0.077 +0.355 -0.025 -0.073 False
TSLA   30  5                             all    raw  -0.83 146  -0.11  99  -0.62  245 -0.208 -0.091 +0.250 -0.016 -0.062 False
TSLA    7  5               corr break < -0.3    raw  -0.30  17  -1.46  16  -0.62   33 -0.537 -0.191 +0.482 -0.114 -0.188 False
TSLA   30  5       cheap IV/HAR + |r| top20% hedged  -0.58   1  -0.99   0  -0.63    1 -0.149 -0.032 +0.083 -0.016 -0.055 False
TSLA    7  1                     rich IV/HAR hedged  -1.46  43  -0.65 259  -0.63  302 -0.154 -0.051 +0.147 -0.015 -0.049 False
TSLA    7 10                             all hedged  -1.24  73   0.19  49  -0.64  122 -0.327 -0.090 +0.290 -0.037 -0.083 False
TSLA    7 10 corr break, no earnings in hold    raw  -0.39   7  -1.09   8  -0.65   15 -0.581 -0.301 +0.413 -0.151 -0.223 False
TSLA   30  5                     VIX 5d jump    raw  -0.99  26  -0.81  18  -0.66   44 -0.240 -0.107 +0.179 -0.057 -0.096 False
TSLA   30  1       cheap IV/HAR + |r| top20% hedged  -0.53   8  -0.86   2  -0.66   10 -0.070 -0.022 +0.027 -0.020 -0.026 False
TSLA   30 10 corr break, no earnings in hold    raw  -0.44   7  -1.34   8  -0.68   15 -0.337 -0.194 +0.250 -0.100 -0.151 False
TSLA    7  1                    cheap IV/HAR    raw  -0.73  91  -0.59  48  -0.68  139 -0.154 -0.069 +0.146 -0.022 -0.051 False
TSLA   30 10                             all hedged  -1.35  71   0.15  49  -0.68  120 -0.228 -0.073 +0.200 -0.029 -0.059 False
TSLA    7  5            shock day |r| top10% hedged  -0.45   8  -1.23   6  -0.73   14 -0.351 -0.156 +0.352 -0.091 -0.132 False
TSLA   30  5 corr break, no earnings in hold hedged  -0.48  16  -1.50  15  -0.74   31 -0.153 -0.073 +0.124 -0.045 -0.064 False
TSLA    7  1                    cheap IV/HAR hedged  -0.79  91  -0.65  48  -0.74  139 -0.155 -0.069 +0.161 -0.023 -0.052 False
TSLA   30  5 corr break, no earnings in hold    raw  -0.34  16  -1.87  15  -0.74   31 -0.196 -0.091 +0.108 -0.053 -0.087 False
TSLA    7  5 corr break, no earnings in hold hedged  -0.33  16  -1.35  15  -0.78   31 -0.326 -0.118 +0.293 -0.075 -0.111 False
TSLA    7 10               corr break < -0.3    raw  -0.50   8  -1.29   9  -0.81   17 -0.611 -0.318 +0.350 -0.188 -0.262 False
TSLA   30  5                     VIX 5d jump hedged  -1.41  26  -0.24  18  -0.82   44 -0.190 -0.070 +0.166 -0.036 -0.058 False
TSLA    7  1                   cheap IV rank    raw  -1.07 311  -0.51 225  -0.85  536 -0.169 -0.073 +0.188 -0.018 -0.051 False
TSLA    7  5               corr break < -0.3 hedged  -0.66  17  -1.44  16  -0.87   33 -0.335 -0.129 +0.267 -0.088 -0.125 False
TSLA   30  1                    rich IV/RV20    raw  -1.25 133  -0.16  72  -0.87  205 -0.087 -0.035 +0.075 -0.015 -0.031 False
TSLA   30  5                   cheap IV rank hedged  -0.81  63  -1.27  27  -0.91   90 -0.164 -0.072 +0.132 -0.034 -0.060 False
TSLA    7  1 corr break, no earnings in hold    raw  -0.73  89  -1.21  80  -0.94  169 -0.151 -0.067 +0.118 -0.023 -0.047 False
TSLA   30 10               corr break < -0.3    raw  -0.66   8  -1.49   9  -0.94   17 -0.367 -0.205 +0.195 -0.127 -0.174 False
TSLA   30  1               VIX backwardation hedged  -1.85  17  -0.50  38  -0.94   55 -0.118 -0.044 +0.073 -0.029 -0.047 False
TSLA    7  1                   cheap IV rank hedged  -1.08 311  -0.75 225  -0.95  536 -0.172 -0.073 +0.188 -0.019 -0.052 False
TSLA   30  5               corr break < -0.3 hedged  -0.80  17  -1.63  16  -0.97   33 -0.159 -0.080 +0.114 -0.052 -0.070 False
TSLA   30  1               VIX backwardation    raw  -1.87  17  -0.55  38  -0.98   55 -0.113 -0.043 +0.042 -0.030 -0.049 False
TSLA   30  1                   cheap IV/RV20    raw  -1.24 100  -0.85 131  -0.98  231 -0.085 -0.031 +0.062 -0.013 -0.028 False
TSLA   30  5               corr break < -0.3    raw  -0.58  17  -1.98  16  -0.98   33 -0.231 -0.103 +0.088 -0.064 -0.098 False
TSLA    7 10 corr break, no earnings in hold hedged  -0.53   7  -1.53   8  -0.98   15 -0.283 -0.146 +0.119 -0.108 -0.137 False
TSLA   30 10 corr break, no earnings in hold hedged  -0.71   7  -1.46   8  -0.99   15 -0.208 -0.106 +0.080 -0.073 -0.103 False
TSLA   30  1                    rich IV/RV20 hedged  -1.41 133  -0.32  72  -1.05  205 -0.088 -0.031 +0.062 -0.017 -0.032 False
TSLA    7  1 corr break, no earnings in hold hedged  -0.70  89  -1.57  80  -1.06  169 -0.153 -0.072 +0.122 -0.026 -0.050 False
TSLA    7  1               corr break < -0.3    raw  -0.99  91  -1.25  81  -1.10  172 -0.152 -0.070 +0.114 -0.028 -0.051 False
TSLA    7  1                     VIX 5d jump    raw  -2.33 121   0.05  89  -1.15  210 -0.193 -0.074 +0.163 -0.033 -0.066 False
TSLA   30  1                    cheap IV/HAR    raw  -1.14  87  -1.21  38  -1.15  125 -0.065 -0.025 +0.059 -0.013 -0.023 False
TSLA   30  1                   cheap IV/RV20 hedged  -1.43 100  -1.01 131  -1.15  231 -0.082 -0.031 +0.063 -0.014 -0.028 False
TSLA    7  1                     VIX 5d jump hedged  -2.18 121  -0.09  89  -1.17  210 -0.191 -0.073 +0.153 -0.034 -0.066 False
TSLA   30 10               corr break < -0.3 hedged  -0.93   8  -1.65   9  -1.18   17 -0.237 -0.121 +0.062 -0.091 -0.119 False
TSLA   30  5                             all hedged  -1.92 146  -0.31  99  -1.18  245 -0.164 -0.062 +0.152 -0.027 -0.050 False
TSLA    7 10               corr break < -0.3 hedged  -0.77   8  -1.70   9  -1.19   17 -0.304 -0.167 +0.093 -0.134 -0.164 False
TSLA    7  1               corr break < -0.3 hedged  -0.96  91  -1.58  81  -1.20  172 -0.157 -0.072 +0.118 -0.030 -0.054 False
TSLA    7  1            shock day |r| top10%    raw  -1.53  40  -0.91  33  -1.29   73 -0.187 -0.100 +0.092 -0.061 -0.094 False
TSLA    7  1            shock day |r| top10% hedged  -1.61  40  -0.95  33  -1.35   73 -0.187 -0.093 +0.051 -0.063 -0.095 False
TSLA   30  1            shock day |r| top10%    raw  -1.46  40  -1.21  33  -1.36   73 -0.113 -0.040 +0.036 -0.036 -0.053 False
TSLA   30  1                    cheap IV/HAR hedged  -1.38  87  -1.47  38  -1.40  125 -0.061 -0.025 +0.043 -0.015 -0.024 False
TSLA    7  1                             all    raw  -2.08 747  -0.63 500  -1.49 1247 -0.170 -0.067 +0.172 -0.019 -0.053 False
TSLA   30  1            shock day |r| top10% hedged  -1.61  40  -1.38  33  -1.52   73 -0.116 -0.045 +0.027 -0.039 -0.054 False
TSLA    7  1                             all hedged  -2.16 747  -0.90 500  -1.65 1247 -0.172 -0.068 +0.164 -0.021 -0.053 False
TSLA   30  1                     rich IV/HAR    raw  -1.78  35  -2.31 288  -1.71  323 -0.084 -0.031 +0.051 -0.017 -0.030 False
TSLA   30  1                     rich IV/HAR hedged  -2.35  35  -2.59 288  -1.96  323 -0.082 -0.028 +0.044 -0.018 -0.031 False
TSLA   30  1                   cheap IV rank    raw  -2.42 311  -3.40 145  -2.55  456 -0.079 -0.034 +0.043 -0.022 -0.033 False
TSLA   30  1                     VIX 5d jump hedged  -3.62 121  -1.57  89  -2.77  210 -0.109 -0.042 +0.062 -0.033 -0.043 False
TSLA   30  1                   cheap IV rank hedged  -2.59 311  -3.96 145  -2.78  456 -0.078 -0.034 +0.039 -0.023 -0.034 False
TSLA   30  1 corr break, no earnings in hold    raw  -2.56  89  -3.39  80  -2.89  169 -0.073 -0.035 +0.029 -0.026 -0.033 False
TSLA   30  1 corr break, no earnings in hold hedged  -2.45  89  -3.70  80  -2.92  169 -0.073 -0.035 +0.022 -0.026 -0.034 False
TSLA   30  1                     VIX 5d jump    raw  -3.84 121  -1.73  89  -2.97  210 -0.102 -0.040 +0.050 -0.033 -0.043 False
TSLA   30  1               corr break < -0.3    raw  -2.68  91  -3.47  81  -2.99  172 -0.075 -0.036 +0.029 -0.028 -0.035 False
TSLA   30  1               corr break < -0.3 hedged  -2.59  91  -3.78  81  -3.02  172 -0.079 -0.035 +0.019 -0.028 -0.035 False
TSLA   30  1                             all    raw  -6.34 745  -3.55 500  -5.19 1245 -0.090 -0.036 +0.049 -0.025 -0.037 False
TSLA   30  1                             all hedged  -6.58 745  -3.87 500  -5.47 1245 -0.089 -0.036 +0.047 -0.026 -0.037 False
```
