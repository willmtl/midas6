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
META 15:50 NBBO, 1504 sessions; Sharpe annualized on h-session blocks (cash when off); pass (Sharpe >= 3 both halves): 0 of 168
  tk  dte  h                          signal    leg    sh1  n1    sh2  n2     sh    n    q10    q50    q90   mean   trim  pass
META    7  1            earnings inside hold    raw   0.56  12   0.52   8   0.54   20 -0.462 -0.029 +1.313 +0.209 +0.114 False
META   30  5            earnings inside hold hedged   0.56  12   0.47   8   0.54   20 -0.311 -0.002 +0.732 +0.167 +0.061 False
META    7  1            earnings inside hold hedged   0.54  12   0.50   8   0.53   20 -0.474 -0.021 +1.122 +0.203 +0.097 False
META   30 10            earnings inside hold hedged   0.56  12   0.53   8   0.51   20 -0.337 -0.017 +0.759 +0.160 +0.052 False
META   30  1            earnings inside hold    raw   0.55  12   0.44   8   0.51   20 -0.311 -0.101 +0.816 +0.136 +0.063 False
META   30 10                    rich IV/RV20 hedged   0.51  18   0.44  18   0.48   36 -0.241 -0.030 +0.443 +0.061 -0.006 False
META   30  1            earnings inside hold hedged   0.50  12   0.42   8   0.47   20 -0.304 -0.065 +0.676 +0.123 +0.046 False
META   30  5            earnings inside hold    raw   0.44  12   0.43   8   0.46   20 -0.375 -0.045 +0.865 +0.126 +0.042 False
META    7  5            earnings inside hold hedged   0.36  10   0.29   7   0.40   17 -0.503 -0.156 +0.742 +0.108 -0.046 False
META   30 10            earnings inside hold    raw   0.09  12   0.78   8   0.29   20 -0.513 -0.136 +1.017 +0.090 -0.003 False
META   30 10                    rich IV/RV20    raw   0.01  18   0.52  18   0.24   36 -0.397 -0.070 +0.636 +0.036 -0.032 False
META    7  5                    rich IV/RV20 hedged   0.26  25  -0.52  28   0.19   53 -0.352 -0.058 +0.352 +0.009 -0.070 False
META    7  5            earnings inside hold    raw   0.14  10   0.17   7   0.18   17 -0.602 -0.113 +0.910 +0.033 -0.077 False
META    7 10                    rich IV/RV20 hedged   0.27  13   0.06  14   0.18   27 -0.411 -0.070 +0.443 +0.021 -0.063 False
META   30  5                    rich IV/RV20    raw   0.25  38   0.04  36   0.17   74 -0.170 -0.046 +0.296 +0.011 -0.033 False
META    7 10            earnings inside hold hedged  -0.20  10   0.37   6   0.14   16 -0.467 -0.106 +0.630 +0.038 -0.064 False
META   30 10                     rich IV/HAR    raw  -0.58   0   0.27  13   0.13   13 -0.367 -0.092 +0.467 +0.007 -0.047 False
META   30 10                     VIX 5d jump hedged   0.35  12  -0.46  10   0.12   22 -0.244 -0.055 +0.164 +0.016 -0.065 False
META   30  5                    rich IV/RV20 hedged   0.07  38  -0.01  36   0.07   74 -0.163 -0.031 +0.177 +0.008 -0.035 False
META    7 10                    rich IV/RV20    raw  -0.34  13   0.38  14   0.04   27 -0.602 -0.119 +0.740 -0.018 -0.102 False
META    7  5 corr break, no earnings in hold    raw   0.65   0  -0.39   9   0.04    9 -0.523 -0.197 +0.684 -0.023 -0.093 False
META    7  5               corr break < -0.3    raw   0.65   0  -0.39   9   0.04    9 -0.523 -0.197 +0.684 -0.023 -0.093 False
META    7  1 corr break, no earnings in hold    raw   0.88   3  -1.15  53   0.02   56 -0.165 -0.064 +0.206 +0.001 -0.042 False
META    7  1               corr break < -0.3    raw   0.88   3  -1.15  53   0.02   56 -0.165 -0.064 +0.206 +0.001 -0.042 False
META    7  1               corr break < -0.3 hedged   0.88   3  -1.04  53   0.01   56 -0.164 -0.059 +0.200 +0.001 -0.041 False
META    7  1 corr break, no earnings in hold hedged   0.88   3  -1.04  53   0.01   56 -0.164 -0.059 +0.200 +0.001 -0.041 False
META    7  5                     rich IV/HAR hedged  -0.25   4   0.26  20   0.01   24 -0.403 -0.045 +0.589 +0.010 -0.044 False
META   30 10                     rich IV/HAR hedged  -0.58   0  -0.01  13  -0.00   13 -0.254 -0.088 +0.385 +0.000 -0.041 False
META    7 10               corr break < -0.3    raw   0.44   0  -0.12   4  -0.02    4 -0.596 -0.074 +0.768 -0.005 -0.069 False
META    7  5                     rich IV/HAR    raw  -0.25   4   0.08  20  -0.03   24 -0.491 -0.061 +0.581 +0.003 -0.073 False
META    7 10 corr break, no earnings in hold    raw   0.44   0  -0.12   4  -0.04    4 -0.596 -0.104 +0.790 -0.016 -0.082 False
META   30 10               corr break < -0.3    raw   0.21   0  -0.10   4  -0.05    4 -0.317 -0.089 +0.435 +0.002 -0.040 False
META   30 10 corr break, no earnings in hold    raw   0.21   0  -0.11   4  -0.07    4 -0.318 -0.093 +0.409 -0.007 -0.049 False
META    7  1                     rich IV/HAR    raw   0.10  28  -0.30  87  -0.10  115 -0.138 -0.024 +0.152 -0.004 -0.043 False
META    7 10     1-3 sessions after earnings    raw  -0.06   3  -0.57   2  -0.12    5 -0.522 -0.132 +0.518 -0.043 -0.106 False
META    7  1                     rich IV/HAR hedged   0.03  28  -0.31  87  -0.14  115 -0.148 -0.027 +0.166 -0.006 -0.043 False
META   30  5               corr break < -0.3    raw   0.66   0  -0.63   9  -0.15    9 -0.177 -0.047 +0.191 -0.020 -0.043 False
META   30  5 corr break, no earnings in hold    raw   0.66   0  -0.63   9  -0.15    9 -0.177 -0.047 +0.191 -0.020 -0.043 False
META    7 10                     rich IV/HAR hedged  -0.58   1  -0.07  12  -0.17   13 -0.470 -0.094 +0.446 -0.009 -0.072 False
META    7  5                    rich IV/RV20    raw   0.04  25  -0.21  28  -0.18   53 -0.493 -0.068 +0.571 -0.001 -0.073 False
META   30 10               VIX backwardation    raw  -0.07   2  -0.58   4  -0.20    6 -0.378 -0.114 +0.419 -0.052 -0.104 False
META   30 10               VIX backwardation hedged   0.42   2  -0.80   4  -0.21    6 -0.245 -0.071 +0.134 +0.003 -0.066 False
META    7 10                     rich IV/HAR    raw  -0.58   1  -0.04  12  -0.23   13 -0.647 -0.115 +0.616 -0.051 -0.112 False
META   30 10            shock day |r| top10% hedged  -0.40   1  -0.44   1  -0.24    2 -0.264 -0.058 +0.216 -0.002 -0.059 False
META    7 10               corr break < -0.3 hedged   0.65   0  -0.64   4  -0.26    4 -0.339 -0.065 +0.220 -0.072 -0.103 False
META   30  5                     rich IV/HAR hedged  -0.58   1  -0.33  25  -0.28   26 -0.203 -0.069 +0.325 -0.023 -0.052 False
META    7  5               VIX backwardation    raw  -0.72   2  -0.02   9  -0.28   11 -0.501 -0.157 +0.423 -0.086 -0.148 False
META    7  1                    rich IV/RV20 hedged   0.19 151  -1.07 136  -0.29  287 -0.164 -0.037 +0.171 -0.009 -0.052 False
META    7  1                    rich IV/RV20    raw   0.17 151  -0.99 136  -0.29  287 -0.164 -0.036 +0.166 -0.009 -0.051 False
META    7 10            shock day |r| top10%    raw  -0.38   1  -0.71   1  -0.29    2 -0.617 -0.228 +0.522 -0.119 -0.197 False
META   30 10                     VIX 5d jump    raw  -0.05  12   0.07  10  -0.29   22 -0.377 -0.120 +0.428 -0.029 -0.090 False
META   30  5               VIX backwardation hedged  -0.62   2  -0.18   9  -0.30   11 -0.227 -0.063 +0.111 -0.036 -0.069 False
META   30 10            shock day |r| top10%    raw  -0.29   1  -0.87   1  -0.31    2 -0.376 -0.159 +0.392 -0.056 -0.119 False
META    7 10            earnings inside hold    raw  -0.94  10   0.64   6  -0.31   16 -0.686 -0.310 +0.863 -0.082 -0.178 False
META    7 10                     VIX 5d jump hedged  -0.56  11  -0.94  10  -0.31   21 -0.350 -0.094 +0.251 -0.027 -0.109 False
META   30 10     1-3 sessions after earnings    raw  -0.38   3  -0.71   2  -0.34    5 -0.361 -0.128 +0.348 -0.062 -0.105 False
META    7 10            shock day |r| top10% hedged  -0.51   1  -0.10   1  -0.34    2 -0.350 -0.094 +0.284 -0.024 -0.092 False
META    7 10                   cheap IV/RV20    raw  -0.42  16  -0.72  11  -0.35   27 -0.581 -0.217 +0.519 -0.115 -0.189 False
META    7 10                     VIX 5d jump    raw  -0.46  11   0.14  10  -0.37   21 -0.589 -0.195 +0.640 -0.055 -0.135 False
META    7 10     1-3 sessions after earnings hedged  -0.55   3  -0.74   2  -0.37    5 -0.347 -0.114 +0.224 -0.087 -0.117 False
META    7  5     1-3 sessions after earnings    raw  -0.60   6  -0.18   6  -0.37   12 -0.449 -0.173 +0.303 -0.094 -0.144 False
META    7  5               VIX backwardation hedged  -0.58   2  -0.16   9  -0.38   11 -0.355 -0.098 +0.263 -0.037 -0.095 False
META   30 10                             all    raw  -0.46  75  -0.29  49  -0.39  124 -0.368 -0.132 +0.423 -0.032 -0.092 False
META   30 10                             all hedged  -0.19  75  -0.81  49  -0.40  124 -0.244 -0.069 +0.175 -0.023 -0.071 False
META    7 10                    cheap IV/HAR    raw  -0.52  16  -0.42   5  -0.40   21 -0.581 -0.214 +0.519 -0.090 -0.151 False
META    7 10 corr break, no earnings in hold hedged   0.65   0  -0.85   4  -0.41    4 -0.340 -0.068 +0.177 -0.080 -0.112 False
META   30  5               VIX backwardation    raw  -0.77   2  -0.45   9  -0.41   11 -0.210 -0.084 +0.215 -0.054 -0.076 False
META    7  5            shock day |r| top10%    raw  -0.85  10  -0.34   1  -0.44   11 -0.553 -0.261 +0.500 -0.135 -0.215 False
META   30 10       cheap IV/HAR + |r| top20% hedged  -0.69   2  -0.00   1  -0.44    3 -0.280 -0.134 +0.061 -0.115 -0.139 False
META   30 10                   cheap IV/RV20    raw  -0.27  18  -0.81  11  -0.44   29 -0.342 -0.157 +0.395 -0.062 -0.116 False
META    7 10       cheap IV/HAR + |r| top20% hedged  -0.64   2   0.71   1  -0.45    3 -0.399 -0.126 +0.165 -0.134 -0.176 False
META    7 10       cheap IV/HAR + |r| top20%    raw  -0.46   2  -0.71   1  -0.45    3 -0.566 -0.274 +0.372 -0.203 -0.264 False
META    7 10               VIX backwardation    raw  -0.55   1  -0.33   4  -0.47    5 -0.634 -0.216 +0.513 -0.099 -0.171 False
META   30 10               corr break < -0.3 hedged   0.70   0  -0.77   4  -0.48    4 -0.193 -0.071 +0.094 -0.053 -0.072 False
META    7 10               VIX backwardation hedged  -0.60   1  -0.62   4  -0.50    5 -0.355 -0.098 +0.225 -0.034 -0.116 False
META   30 10     1-3 sessions after earnings hedged  -0.62   3  -0.78   2  -0.50    5 -0.293 -0.108 +0.112 -0.092 -0.115 False
META   30  5                     rich IV/HAR    raw  -0.58   1  -0.78  25  -0.51   26 -0.199 -0.082 +0.171 -0.036 -0.069 False
META   30 10 corr break, no earnings in hold hedged   0.70   0  -0.82   4  -0.52    4 -0.193 -0.074 +0.072 -0.059 -0.077 False
META    7  5            shock day |r| top10% hedged  -0.56  10  -0.22   1  -0.53   11 -0.374 -0.114 +0.212 -0.068 -0.103 False
META   30  5            shock day |r| top10% hedged  -0.71  10  -0.19   1  -0.53   11 -0.213 -0.049 +0.189 -0.031 -0.060 False
META   30  5            shock day |r| top10%    raw  -0.62  10  -0.61   1  -0.53   11 -0.266 -0.128 +0.274 -0.065 -0.109 False
META   30 10       cheap IV/HAR + |r| top20%    raw  -0.63   2  -0.71   1  -0.54    3 -0.350 -0.209 +0.038 -0.195 -0.226 False
META    7  5     1-3 sessions after earnings hedged  -0.68   6  -1.17   6  -0.56   12 -0.311 -0.124 +0.180 -0.088 -0.121 False
META    7  1               VIX backwardation    raw  -1.20  17  -0.31  37  -0.57   54 -0.198 -0.082 +0.125 -0.034 -0.070 False
META    7  1               VIX backwardation hedged  -1.32  17  -0.35  37  -0.62   54 -0.197 -0.092 +0.143 -0.037 -0.073 False
META   30 10                    cheap IV/HAR    raw  -0.40  16  -1.04   6  -0.62   22 -0.339 -0.156 +0.236 -0.079 -0.119 False
META    7 10                   cheap IV rank    raw  -0.61  28  -0.93  31  -0.67   59 -0.582 -0.231 +0.554 -0.101 -0.167 False
META    7  5               corr break < -0.3 hedged   0.68   0  -1.17   9  -0.69    9 -0.333 -0.085 +0.210 -0.067 -0.099 False
META    7  5 corr break, no earnings in hold hedged   0.68   0  -1.17   9  -0.69    9 -0.333 -0.085 +0.210 -0.067 -0.099 False
META    7  5                     VIX 5d jump    raw  -0.67  25  -0.76  19  -0.70   44 -0.518 -0.234 +0.447 -0.108 -0.172 False
META    7  5       cheap IV/HAR + |r| top20% hedged  -0.71   5  -0.71   1  -0.70    6 -0.329 -0.135 +0.095 -0.127 -0.171 False
META   30  5               corr break < -0.3 hedged   0.69   0  -1.18   9  -0.70    9 -0.153 -0.032 +0.082 -0.039 -0.050 False
META   30  5 corr break, no earnings in hold hedged   0.69   0  -1.18   9  -0.70    9 -0.153 -0.032 +0.082 -0.039 -0.050 False
META    7  5                     VIX 5d jump hedged  -0.67  25  -0.75  19  -0.73   44 -0.379 -0.114 +0.224 -0.062 -0.117 False
META    7  5       cheap IV/HAR + |r| top20%    raw  -1.01   5  -0.71   1  -0.78    6 -0.471 -0.331 -0.008 -0.289 -0.322 False
META   30 10                   cheap IV rank    raw  -0.58  26  -1.03  25  -0.81   51 -0.342 -0.156 +0.341 -0.069 -0.111 False
META   30  5       cheap IV/HAR + |r| top20%    raw  -0.94   6  -0.71   1  -0.82    7 -0.194 -0.140 -0.071 -0.139 -0.148 False
META    7 10                   cheap IV/RV20 hedged  -0.84  16  -0.87  11  -0.82   27 -0.364 -0.091 +0.217 -0.078 -0.108 False
META   30  5       cheap IV/HAR + |r| top20% hedged  -0.92   6  -0.71   1  -0.84    7 -0.183 -0.103 -0.019 -0.101 -0.113 False
META   30  5     1-3 sessions after earnings    raw  -0.93   6  -0.66   6  -0.88   12 -0.215 -0.117 +0.077 -0.095 -0.116 False
META    7  5                   cheap IV/RV20    raw  -0.76  35  -0.70  19  -0.90   54 -0.510 -0.244 +0.490 -0.117 -0.190 False
META   30  5                   cheap IV/RV20    raw  -0.74  35  -1.33  22  -0.93   57 -0.220 -0.106 +0.170 -0.059 -0.095 False
META    7 10                             all    raw  -1.22  70  -0.52  47  -0.93  117 -0.593 -0.200 +0.592 -0.086 -0.157 False
META   30  5     1-3 sessions after earnings hedged  -0.82   6  -1.17   6  -0.99   12 -0.205 -0.106 +0.039 -0.091 -0.106 False
META   30 10                   cheap IV/RV20 hedged  -0.66  18  -1.43  11  -1.00   29 -0.241 -0.085 +0.143 -0.067 -0.086 False
META   30  5                     VIX 5d jump    raw  -0.89  25  -0.98  19  -1.01   44 -0.242 -0.101 +0.184 -0.065 -0.094 False
META    7  5                   cheap IV/RV20 hedged  -1.10  35  -0.91  19  -1.02   54 -0.334 -0.108 +0.221 -0.080 -0.115 False
META    7  5                    cheap IV/HAR    raw  -1.34  35  -0.61  12  -1.07   47 -0.473 -0.210 +0.380 -0.128 -0.180 False
META   30  5                     VIX 5d jump hedged  -1.14  25  -0.77  19  -1.08   44 -0.214 -0.067 +0.089 -0.047 -0.077 False
META    7 10                    cheap IV/HAR hedged  -1.56  16   0.06   5  -1.10   21 -0.360 -0.110 +0.125 -0.115 -0.145 False
META    7 10                             all hedged  -1.46  70  -0.97  47  -1.13  117 -0.374 -0.101 +0.249 -0.064 -0.113 False
META    7  5                             all hedged  -0.83 147  -1.66  98  -1.13  245 -0.361 -0.098 +0.221 -0.062 -0.111 False
META   30  5                             all hedged  -0.94 150  -1.62  99  -1.14  249 -0.189 -0.056 +0.101 -0.034 -0.067 False
META   30  5                             all    raw  -0.94 150  -1.40  99  -1.15  249 -0.214 -0.082 +0.169 -0.037 -0.076 False
META   30  1 corr break, no earnings in hold    raw   0.51   3  -2.95  53  -1.18   56 -0.079 -0.034 +0.040 -0.024 -0.034 False
META   30  1               corr break < -0.3    raw   0.51   3  -2.95  53  -1.18   56 -0.079 -0.034 +0.040 -0.024 -0.034 False
META    7  5                             all    raw  -0.94 147  -1.13  98  -1.19  245 -0.496 -0.183 +0.499 -0.076 -0.145 False
META   30 10                    cheap IV/HAR hedged  -1.59  16  -0.46   6  -1.22   22 -0.242 -0.083 +0.073 -0.084 -0.100 False
META    7  1            shock day |r| top10% hedged  -1.53  72  -0.88  24  -1.31   96 -0.196 -0.090 +0.101 -0.057 -0.089 False
META   30  1               corr break < -0.3 hedged   0.53   3  -3.03  53  -1.36   56 -0.080 -0.037 +0.032 -0.025 -0.034 False
META   30  1 corr break, no earnings in hold hedged   0.53   3  -3.03  53  -1.36   56 -0.080 -0.037 +0.032 -0.025 -0.034 False
META    7  1            shock day |r| top10%    raw  -1.63  72  -1.10  24  -1.43   96 -0.198 -0.096 +0.113 -0.061 -0.092 False
META   30  1               VIX backwardation hedged  -1.64  17  -1.44  37  -1.43   54 -0.122 -0.046 +0.082 -0.038 -0.050 False
META   30  1               VIX backwardation    raw  -1.56  17  -1.59  37  -1.50   54 -0.123 -0.045 +0.055 -0.039 -0.050 False
META   30  5                    cheap IV/HAR    raw  -1.53  33  -1.80  11  -1.51   44 -0.201 -0.106 +0.110 -0.075 -0.095 False
META    7  5                   cheap IV rank    raw  -1.47  80  -1.53  67  -1.52  147 -0.498 -0.227 +0.444 -0.117 -0.177 False
META    7  1       cheap IV/HAR + |r| top20% hedged  -1.75  17  -1.20   3  -1.52   20 -0.189 -0.129 -0.014 -0.100 -0.113 False
META   30  1            shock day |r| top10% hedged  -1.61  71  -1.71  24  -1.53   95 -0.109 -0.050 +0.022 -0.037 -0.054 False
META    7  1     1-3 sessions after earnings    raw  -1.10  36  -2.25  24  -1.53   60 -0.192 -0.064 +0.085 -0.057 -0.071 False
META   30  5                   cheap IV/RV20 hedged  -1.33  35  -1.85  22  -1.57   57 -0.188 -0.075 +0.090 -0.061 -0.077 False
META    7  1       cheap IV/HAR + |r| top20%    raw  -1.86  17  -1.22   3  -1.61   20 -0.184 -0.125 -0.030 -0.107 -0.120 False
META   30  1                    rich IV/RV20    raw  -1.76 169  -1.52 169  -1.62  338 -0.077 -0.032 +0.023 -0.022 -0.038 False
META    7  1     1-3 sessions after earnings hedged  -1.26  36  -2.41  24  -1.67   60 -0.194 -0.066 +0.077 -0.060 -0.074 False
META   30  1            shock day |r| top10%    raw  -1.76  71  -1.89  24  -1.67   95 -0.109 -0.051 +0.018 -0.039 -0.055 False
META   30  1                     rich IV/HAR    raw  -1.00   3  -2.65 127  -1.70  130 -0.084 -0.033 +0.022 -0.029 -0.042 False
META   30  5                   cheap IV rank    raw  -1.72  54  -1.62  45  -1.71   99 -0.204 -0.108 +0.146 -0.068 -0.092 False
META   30  1                     rich IV/HAR hedged  -0.99   3  -2.68 127  -1.73  130 -0.091 -0.037 +0.019 -0.030 -0.043 False
META   30  1       cheap IV/HAR + |r| top20%    raw  -1.87  16  -1.62   7  -1.75   23 -0.107 -0.057 +0.003 -0.060 -0.067 False
META    7  5                    cheap IV/HAR hedged  -2.38  35  -0.53  12  -1.78   47 -0.339 -0.128 +0.121 -0.120 -0.146 False
META   30  5                    cheap IV/HAR hedged  -2.36  33  -0.63  11  -1.80   44 -0.179 -0.075 +0.040 -0.069 -0.081 False
META   30 10                   cheap IV rank hedged  -1.66  26  -2.01  25  -1.81   51 -0.242 -0.092 +0.085 -0.084 -0.101 False
META   30  1       cheap IV/HAR + |r| top20% hedged  -2.01  16  -1.58   7  -1.84   23 -0.099 -0.057 -0.030 -0.059 -0.066 False
META   30  1                    rich IV/RV20 hedged  -2.03 169  -1.72 169  -1.86  338 -0.076 -0.031 +0.019 -0.024 -0.039 False
META    7  1                     VIX 5d jump    raw  -1.89 123  -1.85  88  -1.87  211 -0.197 -0.080 +0.136 -0.049 -0.075 False
META    7 10                   cheap IV rank hedged  -1.92  28  -2.16  31  -1.93   59 -0.376 -0.143 +0.135 -0.126 -0.157 False
META    7  1                     VIX 5d jump hedged  -2.02 123  -1.96  88  -2.00  211 -0.202 -0.081 +0.128 -0.052 -0.078 False
META    7  1                   cheap IV/RV20    raw  -2.05 161  -2.06  97  -2.04  258 -0.186 -0.083 +0.141 -0.046 -0.071 False
META   30  1     1-3 sessions after earnings    raw  -1.88  36  -2.71  24  -2.13   60 -0.141 -0.055 +0.028 -0.059 -0.065 False
META    7  1                   cheap IV/RV20 hedged  -2.22 161  -2.12  97  -2.18  258 -0.183 -0.083 +0.121 -0.047 -0.072 False
META   30  1     1-3 sessions after earnings hedged  -1.96  36  -2.79  24  -2.20   60 -0.139 -0.054 +0.014 -0.061 -0.067 False
META    7  5                   cheap IV rank hedged  -2.33  80  -2.53  67  -2.42  147 -0.373 -0.124 +0.173 -0.108 -0.142 False
META   30  5                   cheap IV rank hedged  -2.55  54  -2.92  45  -2.70   99 -0.184 -0.076 +0.054 -0.067 -0.080 False
META    7  1                    cheap IV/HAR    raw  -3.66 185  -2.05  62  -3.06  247 -0.177 -0.096 +0.092 -0.061 -0.082 False
META    7  1                    cheap IV/HAR hedged  -3.90 185  -2.20  62  -3.26  247 -0.178 -0.095 +0.099 -0.063 -0.083 False
META    7  1                             all    raw  -3.04 750  -3.95 499  -3.39 1249 -0.179 -0.075 +0.141 -0.039 -0.068 False
META    7  1                             all hedged  -3.04 750  -4.00 499  -3.41 1249 -0.179 -0.074 +0.134 -0.039 -0.068 False
META   30  1                     VIX 5d jump hedged  -3.80 123  -3.46  88  -3.66  211 -0.133 -0.045 +0.026 -0.049 -0.059 False
META   30  1                     VIX 5d jump    raw  -3.79 123  -3.59  88  -3.70  211 -0.129 -0.044 +0.033 -0.049 -0.058 False
META    7  1                   cheap IV rank    raw  -3.11 435  -4.97 395  -3.88  830 -0.181 -0.087 +0.139 -0.047 -0.073 False
META    7  1                   cheap IV rank hedged  -3.25 435  -4.95 395  -3.96  830 -0.180 -0.087 +0.133 -0.048 -0.073 False
META   30  1                    cheap IV/HAR    raw  -4.85 160  -3.03  51  -4.19  211 -0.087 -0.039 +0.025 -0.036 -0.042 False
META   30  1                   cheap IV/RV20    raw  -3.95 151  -5.19 111  -4.37  262 -0.101 -0.050 +0.028 -0.042 -0.051 False
META   30  1                   cheap IV/RV20 hedged  -4.01 151  -5.43 111  -4.51  262 -0.101 -0.050 +0.025 -0.042 -0.050 False
META   30  1                    cheap IV/HAR hedged  -5.15 160  -3.45  51  -4.52  211 -0.085 -0.040 +0.015 -0.037 -0.042 False
META   30  1                   cheap IV rank    raw  -5.34 269  -6.86 229  -5.90  498 -0.093 -0.043 +0.028 -0.040 -0.047 False
META   30  1                   cheap IV rank hedged  -5.56 269  -7.32 229  -6.19  498 -0.093 -0.045 +0.020 -0.041 -0.048 False
META   30  1                             all    raw  -6.40 749  -6.31 499  -6.34 1248 -0.103 -0.041 +0.026 -0.037 -0.049 False
META   30  1                             all hedged  -6.53 749  -6.81 499  -6.60 1248 -0.103 -0.041 +0.022 -0.038 -0.049 False
```
