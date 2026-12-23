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
AVGO 15:50 NBBO, 1504 sessions; Sharpe annualized on h-session blocks (cash when off); pass (Sharpe >= 3 both halves): 0 of 168
  tk  dte  h                          signal    leg    sh1  n1    sh2  n2     sh    n    q10    q50    q90   mean   trim  pass
AVGO   30 10 corr break, no earnings in hold hedged  -0.58   1   0.48   5   0.29    6 -0.183 -0.051 +0.569 +0.054 +0.005 False
AVGO   30 10               corr break < -0.3 hedged  -0.58   1   0.48   5   0.29    6 -0.183 -0.051 +0.569 +0.054 +0.005 False
AVGO   30 10                    cheap IV/HAR hedged  -1.02   7   0.67  31   0.29   38 -0.217 -0.067 +0.325 +0.039 -0.035 False
AVGO   30  5            earnings inside hold    raw  -0.40  12   0.92   8   0.24   20 -0.482 -0.164 +1.128 +0.084 -0.026 False
AVGO   30  5                    cheap IV/HAR    raw   0.22  15   0.28  68   0.17   83 -0.225 -0.073 +0.289 +0.017 -0.045 False
AVGO    7  5       cheap IV/HAR + |r| top20% hedged  -0.70   3   0.30  12   0.16   15 -0.385 -0.152 +0.689 +0.012 -0.105 False
AVGO   30 10       cheap IV/HAR + |r| top20% hedged  -0.58   2   0.25   9   0.11   11 -0.220 -0.086 +0.360 +0.026 -0.047 False
AVGO   30  5                     rich IV/HAR    raw  -1.02  10   0.61  11   0.11   21 -0.287 -0.082 +0.274 -0.002 -0.075 False
AVGO   30  5 corr break, no earnings in hold hedged  -0.92   6   0.42  11   0.11   17 -0.149 -0.039 +0.237 +0.009 -0.031 False
AVGO   30  5               corr break < -0.3 hedged  -0.92   6   0.42  11   0.11   17 -0.149 -0.039 +0.237 +0.009 -0.031 False
AVGO   30  5       cheap IV/HAR + |r| top20% hedged  -0.86   3   0.45  17   0.11   20 -0.194 -0.075 +0.253 +0.012 -0.046 False
AVGO    7  5               VIX backwardation hedged  -0.73   3   0.38   9   0.05   12 -0.330 -0.102 +0.577 +0.023 -0.080 False
AVGO   30 10                    cheap IV/HAR    raw  -1.12   7   0.41  31   0.05   38 -0.355 -0.115 +0.398 +0.016 -0.076 False
AVGO    7  5            shock day |r| top10% hedged  -0.98  10   0.48   7   0.04   17 -0.406 -0.162 +0.460 -0.035 -0.115 False
AVGO    7  5               corr break < -0.3 hedged  -0.83   6   0.35  11   0.04   17 -0.390 -0.090 +0.689 +0.015 -0.061 False
AVGO    7  5 corr break, no earnings in hold hedged  -0.83   6   0.35  11   0.04   17 -0.390 -0.090 +0.689 +0.015 -0.061 False
AVGO    7  5                    cheap IV/HAR hedged  -0.68  12   0.03  57   0.03   69 -0.377 -0.114 +0.362 +0.001 -0.103 False
AVGO   30 10            earnings inside hold    raw  -0.31  11   0.51   5   0.02   16 -0.551 -0.282 +1.039 +0.007 -0.126 False
AVGO    7 10                    cheap IV/HAR hedged  -1.00   7   0.31  26   0.02   33 -0.356 -0.109 +0.452 +0.008 -0.090 False
AVGO   30  5                    cheap IV/HAR hedged  -0.32  15   0.27  68   0.01   83 -0.177 -0.057 +0.203 +0.005 -0.046 False
AVGO    7  5                     rich IV/HAR    raw  -0.15   9   0.11   5  -0.03   14 -0.623 -0.196 +0.405 -0.041 -0.160 False
AVGO   30 10                    rich IV/RV20    raw  -1.35  10   0.60   8  -0.05   18 -0.519 -0.165 +0.452 -0.033 -0.146 False
AVGO    7 10               corr break < -0.3 hedged  -0.58   1   0.02   5  -0.08    6 -0.383 -0.105 +0.563 -0.004 -0.068 False
AVGO    7 10 corr break, no earnings in hold hedged  -0.58   1   0.02   5  -0.08    6 -0.383 -0.105 +0.563 -0.004 -0.068 False
AVGO    7  5                    cheap IV/HAR    raw   0.33  12  -0.21  57  -0.08   69 -0.499 -0.165 +0.696 -0.006 -0.097 False
AVGO   30 10                   cheap IV/RV20    raw  -0.81  18   0.50  16  -0.10   34 -0.381 -0.133 +0.493 -0.017 -0.084 False
AVGO    7  5            earnings inside hold hedged  -1.37  12   0.66   5  -0.12   17 -0.611 -0.197 +0.333 -0.077 -0.200 False
AVGO    7  1            earnings inside hold    raw  -1.49  12   0.93   8  -0.13   20 -0.476 -0.195 +0.458 -0.033 -0.128 False
AVGO   30 10 corr break, no earnings in hold    raw  -0.58   1  -0.17   5  -0.13    6 -0.304 -0.058 +0.262 -0.044 -0.078 False
AVGO   30 10               corr break < -0.3    raw  -0.58   1  -0.17   5  -0.13    6 -0.304 -0.058 +0.262 -0.044 -0.078 False
AVGO   30  5            shock day |r| top10% hedged  -1.40  12   0.42   9  -0.13   21 -0.230 -0.082 +0.249 -0.018 -0.070 False
AVGO    7  5                     rich IV/HAR hedged  -0.34   9  -0.03   5  -0.16   14 -0.414 -0.113 +0.406 -0.040 -0.103 False
AVGO   30 10            earnings inside hold hedged  -0.84  11   0.69   5  -0.17   16 -0.427 -0.105 +0.338 -0.024 -0.102 False
AVGO    7 10                     rich IV/HAR hedged  -0.51   2   0.14   3  -0.17    5 -0.425 -0.040 +0.363 -0.047 -0.105 False
AVGO   30 10                     rich IV/HAR hedged  -0.81   5   0.64   5  -0.18   10 -0.315 -0.031 +0.311 -0.034 -0.078 False
AVGO   30 10       cheap IV/HAR + |r| top20%    raw  -0.58   2  -0.36   9  -0.18   11 -0.378 -0.124 +0.317 -0.033 -0.121 False
AVGO    7 10            shock day |r| top10% hedged  -0.83   5   0.06   4  -0.18    9 -0.375 -0.152 +0.322 -0.051 -0.118 False
AVGO    7  5            earnings inside hold    raw  -0.86  12   0.33   5  -0.19   17 -0.728 -0.394 +0.832 -0.078 -0.236 False
AVGO    7  5       cheap IV/HAR + |r| top20%    raw  -0.14   3  -0.28  12  -0.20   15 -0.510 -0.217 +0.467 -0.047 -0.146 False
AVGO   30  5            earnings inside hold hedged  -1.47  12   0.91   8  -0.21   20 -0.426 -0.140 +0.328 -0.032 -0.101 False
AVGO    7  1            earnings inside hold hedged  -1.57  12   0.94   8  -0.22   20 -0.474 -0.201 +0.465 -0.054 -0.141 False
AVGO    7 10                     VIX 5d jump hedged  -1.14  12   0.30  10  -0.23   22 -0.413 -0.164 +0.261 -0.055 -0.144 False
AVGO    7  5                     VIX 5d jump hedged  -1.34  24   0.55  19  -0.25   43 -0.403 -0.115 +0.380 -0.042 -0.110 False
AVGO   30  5       cheap IV/HAR + |r| top20%    raw  -0.58   3  -0.15  17  -0.26   20 -0.233 -0.084 +0.332 +0.015 -0.052 False
AVGO   30 10            shock day |r| top10% hedged  -0.98   6  -0.01   4  -0.27   10 -0.269 -0.105 +0.261 -0.034 -0.088 False
AVGO   30 10                     VIX 5d jump hedged  -1.23  14   0.40  10  -0.27   24 -0.318 -0.097 +0.228 -0.039 -0.100 False
AVGO   30  5               VIX backwardation hedged  -0.97   5   0.07   9  -0.28   14 -0.218 -0.087 +0.232 -0.027 -0.079 False
AVGO    7 10               VIX backwardation hedged  -0.53   3   0.06   4  -0.30    7 -0.347 -0.124 +0.305 -0.008 -0.112 False
AVGO    7 10                   cheap IV/RV20 hedged  -1.34   9  -0.00  15  -0.30   24 -0.374 -0.122 +0.224 -0.049 -0.129 False
AVGO    7  5            shock day |r| top10%    raw  -0.52  10  -0.38   7  -0.30   17 -0.576 -0.253 +0.581 -0.112 -0.190 False
AVGO    7  5               VIX backwardation    raw  -0.95   3  -0.39   9  -0.32   12 -0.567 -0.261 +0.579 -0.114 -0.173 False
AVGO   30 10                   cheap IV/RV20 hedged  -1.35  18   0.25  16  -0.35   34 -0.254 -0.080 +0.162 -0.040 -0.091 False
AVGO   30 10                    rich IV/RV20 hedged  -1.26  10   0.46   8  -0.35   18 -0.459 -0.080 +0.167 -0.058 -0.126 False
AVGO    7  5                    rich IV/RV20 hedged  -1.22  21   0.73  18  -0.35   39 -0.498 -0.142 +0.380 -0.056 -0.140 False
AVGO    7  1               corr break < -0.3    raw  -0.59  22  -0.24  59  -0.36   81 -0.180 -0.096 +0.195 -0.020 -0.066 False
AVGO    7  1 corr break, no earnings in hold    raw  -0.59  22  -0.24  59  -0.36   81 -0.180 -0.096 +0.195 -0.020 -0.066 False
AVGO    7 10       cheap IV/HAR + |r| top20% hedged  -0.58   2  -0.45   7  -0.38    9 -0.381 -0.152 +0.315 -0.051 -0.130 False
AVGO   30  1            earnings inside hold    raw  -1.73  12   0.71   8  -0.39   20 -0.381 -0.135 +0.174 -0.069 -0.136 False
AVGO   30 10               VIX backwardation    raw  -0.76   4  -0.50   4  -0.39    8 -0.409 -0.198 +0.202 -0.118 -0.163 False
AVGO    7 10                   cheap IV/RV20    raw  -1.24   9   0.13  15  -0.41   24 -0.568 -0.230 +0.602 -0.090 -0.177 False
AVGO    7  1 corr break, no earnings in hold hedged  -0.67  22  -0.29  59  -0.42   81 -0.181 -0.090 +0.206 -0.023 -0.066 False
AVGO    7  1               corr break < -0.3 hedged  -0.67  22  -0.29  59  -0.42   81 -0.181 -0.090 +0.206 -0.023 -0.066 False
AVGO   30  5                     rich IV/HAR hedged  -1.04  10   0.29  11  -0.42   21 -0.265 -0.037 +0.231 -0.038 -0.061 False
AVGO    7 10                    cheap IV/HAR    raw  -1.11   7  -0.27  26  -0.42   33 -0.580 -0.229 +0.580 -0.085 -0.176 False
AVGO   30 10               VIX backwardation hedged  -0.58   4  -0.40   4  -0.44    8 -0.246 -0.124 +0.197 -0.034 -0.099 False
AVGO    7 10                     rich IV/HAR    raw  -0.58   2  -0.76   3  -0.44    5 -0.709 -0.291 +0.597 -0.034 -0.240 False
AVGO    7  5     1-3 sessions after earnings    raw  -0.61   7  -0.15   6  -0.44   13 -0.543 -0.254 +0.628 -0.089 -0.158 False
AVGO    7 10               VIX backwardation    raw  -0.65   3  -0.75   4  -0.50    7 -0.654 -0.293 +0.426 -0.191 -0.262 False
AVGO   30 10            shock day |r| top10%    raw  -0.80   6  -0.59   4  -0.50   10 -0.424 -0.207 +0.228 -0.125 -0.178 False
AVGO    7  5                    rich IV/RV20    raw  -1.28  21   0.23  18  -0.52   39 -0.639 -0.210 +0.437 -0.095 -0.196 False
AVGO   30  1            earnings inside hold hedged  -1.77  12   0.70   8  -0.53   20 -0.393 -0.146 +0.216 -0.087 -0.146 False
AVGO    7 10       cheap IV/HAR + |r| top20%    raw  -0.27   2  -0.68   7  -0.54    9 -0.621 -0.324 +0.389 -0.180 -0.242 False
AVGO   30  5            shock day |r| top10%    raw  -0.50  12   0.00   9  -0.54   21 -0.284 -0.111 +0.404 -0.021 -0.085 False
AVGO   30  5               VIX backwardation    raw  -0.99   5  -0.43   9  -0.55   14 -0.276 -0.172 +0.265 -0.076 -0.107 False
AVGO    7 10            earnings inside hold    raw  -1.17  11  -0.21   5  -0.57   16 -0.720 -0.475 +0.582 -0.212 -0.336 False
AVGO   30  5                     VIX 5d jump hedged  -1.89  26   0.23  19  -0.57   45 -0.273 -0.102 +0.113 -0.063 -0.100 False
AVGO   30 10                     rich IV/HAR    raw  -0.67   5  -0.65   5  -0.58   10 -0.402 -0.132 +0.397 -0.055 -0.132 False
AVGO    7  1       cheap IV/HAR + |r| top20%    raw  -1.59  12  -0.34  96  -0.59  108 -0.191 -0.076 +0.189 -0.027 -0.069 False
AVGO    7  1       cheap IV/HAR + |r| top20% hedged  -1.59  12  -0.40  96  -0.63  108 -0.190 -0.077 +0.188 -0.028 -0.068 False
AVGO   30  5 corr break, no earnings in hold    raw  -1.05   6  -0.58  11  -0.65   17 -0.204 -0.097 +0.084 -0.067 -0.091 False
AVGO   30  5               corr break < -0.3    raw  -1.05   6  -0.58  11  -0.65   17 -0.204 -0.097 +0.084 -0.067 -0.091 False
AVGO    7 10 corr break, no earnings in hold    raw  -0.58   1  -1.00   5  -0.67    6 -0.604 -0.267 +0.362 -0.194 -0.241 False
AVGO    7 10               corr break < -0.3    raw  -0.58   1  -1.00   5  -0.67    6 -0.604 -0.267 +0.362 -0.194 -0.241 False
AVGO    7 10     1-3 sessions after earnings hedged  -0.80   3  -0.50   2  -0.68    5 -0.405 -0.210 +0.076 -0.169 -0.209 False
AVGO    7  5                   cheap IV/RV20    raw  -1.16  25  -0.08  29  -0.68   54 -0.536 -0.205 +0.532 -0.084 -0.148 False
AVGO   30 10                     VIX 5d jump    raw  -1.13  14  -0.53  10  -0.69   24 -0.420 -0.187 +0.224 -0.123 -0.176 False
AVGO   30 10     1-3 sessions after earnings    raw  -0.73   5  -0.88   2  -0.70    7 -0.428 -0.227 +0.241 -0.142 -0.192 False
AVGO   30 10     1-3 sessions after earnings hedged  -0.84   5  -0.69   2  -0.70    7 -0.292 -0.128 +0.084 -0.124 -0.144 False
AVGO    7 10            shock day |r| top10%    raw  -0.69   5  -0.85   4  -0.75    9 -0.650 -0.359 +0.303 -0.243 -0.310 False
AVGO    7 10     1-3 sessions after earnings    raw  -0.72   3  -0.88   2  -0.77    5 -0.653 -0.412 +0.165 -0.337 -0.398 False
AVGO    7  5     1-3 sessions after earnings hedged  -0.84   7  -0.36   6  -0.77   13 -0.356 -0.166 +0.288 -0.068 -0.118 False
AVGO   30  5                    rich IV/RV20    raw  -1.80  19   0.43  16  -0.80   35 -0.397 -0.101 +0.155 -0.073 -0.137 False
AVGO    7  5                     VIX 5d jump    raw  -1.76  24   0.24  19  -0.83   43 -0.539 -0.254 +0.414 -0.130 -0.194 False
AVGO    7 10            earnings inside hold hedged  -1.25  11  -0.30   5  -0.85   16 -0.506 -0.198 +0.227 -0.151 -0.201 False
AVGO   30  5     1-3 sessions after earnings    raw  -1.02   7  -0.78   6  -0.85   13 -0.288 -0.143 +0.205 -0.092 -0.130 False
AVGO   30  5                    rich IV/RV20 hedged  -1.88  19   0.33  16  -0.87   35 -0.377 -0.074 +0.075 -0.084 -0.124 False
AVGO    7 10                    rich IV/RV20    raw  -1.44  11  -0.37   8  -0.87   19 -0.713 -0.377 +0.418 -0.224 -0.310 False
AVGO    7  5 corr break, no earnings in hold    raw  -1.16   6  -0.66  11  -0.87   17 -0.553 -0.297 +0.141 -0.218 -0.277 False
AVGO    7  5               corr break < -0.3    raw  -1.16   6  -0.66  11  -0.87   17 -0.553 -0.297 +0.141 -0.218 -0.277 False
AVGO    7  1               VIX backwardation    raw  -2.01  16  -0.00  38  -0.88   54 -0.277 -0.095 +0.184 -0.060 -0.096 False
AVGO   30  5     1-3 sessions after earnings hedged  -0.84   7  -0.41   6  -0.93   13 -0.253 -0.124 +0.107 -0.102 -0.123 False
AVGO    7  1               VIX backwardation hedged  -2.02  16  -0.07  38  -0.93   54 -0.270 -0.094 +0.207 -0.063 -0.097 False
AVGO   30  5                     VIX 5d jump    raw  -1.89  26   0.12  19  -0.94   45 -0.295 -0.129 +0.183 -0.088 -0.123 False
AVGO   30 10                             all    raw  -1.77  73   0.20  45  -0.96  118 -0.441 -0.178 +0.326 -0.080 -0.157 False
AVGO   30  5                   cheap IV/RV20    raw  -1.13  31  -0.53  34  -0.97   65 -0.267 -0.092 +0.206 -0.052 -0.089 False
AVGO    7  1     1-3 sessions after earnings    raw  -2.56  36   0.30  24  -0.97   60 -0.243 -0.110 +0.169 -0.060 -0.093 False
AVGO    7  1     1-3 sessions after earnings hedged  -2.58  36   0.31  24  -0.99   60 -0.242 -0.108 +0.152 -0.061 -0.095 False
AVGO    7  5                   cheap IV/RV20 hedged  -1.51  25  -0.85  29  -1.01   54 -0.400 -0.131 +0.189 -0.103 -0.158 False
AVGO    7 10                    rich IV/RV20 hedged  -1.19  11  -0.88   8  -1.02   19 -0.485 -0.174 +0.236 -0.157 -0.194 False
AVGO    7  1                    cheap IV/HAR hedged  -1.20  68  -1.09 324  -1.03  392 -0.198 -0.090 +0.130 -0.032 -0.076 False
AVGO    7  1                    cheap IV/HAR    raw  -1.11  68  -1.14 324  -1.05  392 -0.198 -0.090 +0.134 -0.032 -0.078 False
AVGO   30 10                             all hedged  -2.98  73   0.68  45  -1.05  118 -0.337 -0.098 +0.206 -0.062 -0.112 False
AVGO    7  1                     rich IV/HAR    raw  -0.89  49  -1.44  47  -1.10   96 -0.259 -0.100 +0.156 -0.060 -0.100 False
AVGO    7  1            shock day |r| top10%    raw  -2.10  51  -0.01  79  -1.11  130 -0.279 -0.112 +0.193 -0.058 -0.105 False
AVGO    7  1            shock day |r| top10% hedged  -2.11  51  -0.04  79  -1.13  130 -0.286 -0.117 +0.211 -0.058 -0.104 False
AVGO    7 10                     VIX 5d jump    raw  -1.42  12  -1.15  10  -1.22   22 -0.633 -0.364 +0.253 -0.254 -0.306 False
AVGO    7  1                     rich IV/HAR hedged  -1.02  49  -1.54  47  -1.22   96 -0.257 -0.100 +0.146 -0.064 -0.101 False
AVGO   30 10                   cheap IV rank hedged  -2.32  26   0.43   6  -1.31   32 -0.409 -0.162 +0.119 -0.130 -0.174 False
AVGO   30  1       cheap IV/HAR + |r| top20%    raw  -1.83  14  -1.44 104  -1.31  118 -0.114 -0.044 +0.070 -0.027 -0.044 False
AVGO    7 10                             all hedged  -3.16  63   0.13  44  -1.32  107 -0.451 -0.156 +0.237 -0.107 -0.168 False
AVGO   30 10                   cheap IV rank    raw  -2.62  26   0.06   6  -1.39   32 -0.511 -0.246 +0.135 -0.189 -0.249 False
AVGO   30  5                   cheap IV rank    raw  -1.82  57   0.33  17  -1.40   74 -0.419 -0.172 +0.165 -0.125 -0.179 False
AVGO   30  1               VIX backwardation hedged  -2.02  16  -0.82  38  -1.51   54 -0.174 -0.065 +0.048 -0.058 -0.075 False
AVGO   30  1               VIX backwardation    raw  -2.01  16  -0.85  38  -1.54   54 -0.164 -0.060 +0.055 -0.056 -0.072 False
AVGO   30  1       cheap IV/HAR + |r| top20% hedged  -1.89  14  -1.82 104  -1.58  118 -0.109 -0.046 +0.056 -0.030 -0.046 False
AVGO   30  1               corr break < -0.3    raw  -1.97  22  -1.61  59  -1.62   81 -0.126 -0.047 +0.017 -0.041 -0.058 False
AVGO   30  1 corr break, no earnings in hold    raw  -1.97  22  -1.61  59  -1.62   81 -0.126 -0.047 +0.017 -0.041 -0.058 False
AVGO   30  5                   cheap IV/RV20 hedged  -1.93  31  -1.05  34  -1.63   65 -0.233 -0.089 +0.093 -0.077 -0.101 False
AVGO   30  1 corr break, no earnings in hold hedged  -1.98  22  -1.61  59  -1.64   81 -0.128 -0.049 +0.028 -0.040 -0.057 False
AVGO   30  1               corr break < -0.3 hedged  -1.98  22  -1.61  59  -1.64   81 -0.128 -0.049 +0.028 -0.040 -0.057 False
AVGO    7 10                   cheap IV rank hedged  -2.60  28  -0.11  10  -1.64   38 -0.500 -0.203 +0.109 -0.176 -0.222 False
AVGO    7 10                   cheap IV rank    raw  -2.55  28  -0.61  10  -1.70   38 -0.688 -0.410 +0.223 -0.299 -0.367 False
AVGO   30  5                             all    raw  -3.18 149   0.17  98  -1.71  247 -0.329 -0.119 +0.192 -0.069 -0.121 False
AVGO   30  5                   cheap IV rank hedged  -3.04  57   0.36  17  -1.76   74 -0.372 -0.124 +0.045 -0.122 -0.161 False
AVGO    7  5                   cheap IV rank    raw  -2.59  68  -0.89  29  -1.77   97 -0.594 -0.330 +0.378 -0.197 -0.268 False
AVGO   30  1            shock day |r| top10%    raw  -2.23  51  -1.21  79  -1.84  130 -0.175 -0.064 +0.084 -0.054 -0.077 False
AVGO    7  5                             all    raw  -3.26 141  -0.61  93  -1.84  234 -0.580 -0.276 +0.434 -0.140 -0.216 False
AVGO    7 10                             all    raw  -2.71  63  -0.71  44  -1.86  107 -0.670 -0.349 +0.373 -0.212 -0.294 False
AVGO    7  5                             all hedged  -3.93 141  -0.10  93  -1.87  234 -0.433 -0.151 +0.215 -0.103 -0.165 False
AVGO    7  1                    rich IV/RV20    raw  -3.72 106   0.58  91  -1.87  197 -0.340 -0.092 +0.121 -0.077 -0.116 False
AVGO    7  5                   cheap IV rank hedged  -3.22  68  -0.46  29  -1.94   97 -0.460 -0.199 +0.097 -0.157 -0.216 False
AVGO   30  1            shock day |r| top10% hedged  -2.32  51  -1.39  79  -1.97  130 -0.175 -0.061 +0.091 -0.055 -0.076 False
AVGO   30  1     1-3 sessions after earnings    raw  -2.79  36  -0.52  24  -2.05   60 -0.293 -0.079 +0.008 -0.103 -0.120 False
AVGO    7  1                    rich IV/RV20 hedged  -3.85 106   0.42  91  -2.11  197 -0.323 -0.093 +0.113 -0.082 -0.118 False
AVGO   30  1     1-3 sessions after earnings hedged  -2.80  36  -0.67  24  -2.13   60 -0.295 -0.080 +0.022 -0.105 -0.121 False
AVGO   30  1                     rich IV/HAR    raw  -2.56  51  -2.09  49  -2.29  100 -0.133 -0.062 +0.034 -0.053 -0.066 False
AVGO   30  1                    cheap IV/HAR    raw  -2.07  70  -2.85 349  -2.31  419 -0.102 -0.046 +0.026 -0.030 -0.048 False
AVGO    7  1                     VIX 5d jump    raw  -3.70 122  -0.28  89  -2.40  211 -0.285 -0.119 +0.099 -0.089 -0.129 False
AVGO   30  5                             all hedged  -4.98 149   0.22  98  -2.45  247 -0.306 -0.088 +0.109 -0.077 -0.112 False
AVGO   30  1                    cheap IV/HAR hedged  -2.27  70  -3.09 349  -2.50  419 -0.100 -0.047 +0.023 -0.031 -0.049 False
AVGO   30  1                     rich IV/HAR hedged  -2.66  51  -2.41  49  -2.52  100 -0.134 -0.062 +0.019 -0.056 -0.069 False
AVGO    7  1                     VIX 5d jump hedged  -3.81 122  -0.38  89  -2.52  211 -0.296 -0.121 +0.120 -0.092 -0.130 False
AVGO   30  1                     VIX 5d jump    raw  -4.32 122  -1.85  89  -3.51  211 -0.249 -0.072 +0.017 -0.082 -0.102 False
AVGO   30  1                     VIX 5d jump hedged  -4.47 122  -2.06  89  -3.66  211 -0.257 -0.076 +0.013 -0.085 -0.104 False
AVGO    7  1                   cheap IV/RV20    raw  -4.54 151  -2.42 161  -3.69  312 -0.260 -0.123 +0.092 -0.100 -0.132 False
AVGO    7  1                   cheap IV/RV20 hedged  -4.56 151  -2.40 161  -3.70  312 -0.270 -0.121 +0.096 -0.098 -0.130 False
AVGO   30  1                    rich IV/RV20    raw  -4.69 102  -1.79  83  -3.76  185 -0.319 -0.065 +0.009 -0.100 -0.113 False
AVGO   30  1                    rich IV/RV20 hedged  -4.69 102  -2.46  83  -3.88  185 -0.321 -0.063 +0.012 -0.102 -0.114 False
AVGO   30  1                   cheap IV/RV20    raw  -4.95 159  -5.00 191  -4.84  350 -0.235 -0.070 +0.020 -0.080 -0.095 False
AVGO    7  1                   cheap IV rank hedged  -7.62 383  -1.40 195  -4.95  578 -0.307 -0.140 +0.050 -0.120 -0.156 False
AVGO   30  1                   cheap IV/RV20 hedged  -5.04 159  -5.29 191  -4.97  350 -0.234 -0.067 +0.017 -0.080 -0.095 False
AVGO    7  1                   cheap IV rank    raw  -7.47 383  -1.49 195  -5.01  578 -0.311 -0.142 +0.052 -0.119 -0.155 False
AVGO   30  1                   cheap IV rank hedged  -8.12 268  -1.21  94  -5.82  362 -0.344 -0.089 -0.008 -0.133 -0.151 False
AVGO   30  1                   cheap IV rank    raw  -8.06 268  -1.24  94  -5.83  362 -0.347 -0.089 -0.010 -0.133 -0.151 False
AVGO    7  1                             all    raw -10.62 750  -2.25 499  -6.73 1249 -0.284 -0.115 +0.084 -0.095 -0.129 False
AVGO    7  1                             all hedged -10.89 750  -2.28 499  -6.82 1249 -0.288 -0.117 +0.085 -0.096 -0.130 False
AVGO   30  1                             all    raw -15.58 750  -4.89 499 -10.98 1249 -0.278 -0.071 +0.008 -0.092 -0.107 False
AVGO   30  1                             all hedged -15.90 750  -5.31 499 -11.32 1249 -0.282 -0.070 +0.008 -0.093 -0.108 False
```
