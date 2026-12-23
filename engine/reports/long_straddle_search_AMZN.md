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
AMZN 15:50 NBBO, 1497 sessions; Sharpe annualized on h-session blocks (cash when off); pass (Sharpe >= 3 both halves): 0 of 168
  tk  dte  h                          signal    leg    sh1  n1    sh2  n2     sh    n    q10    q50    q90   mean   trim  pass
AMZN    7 10     1-3 sessions after earnings    raw   0.17   3   0.54   3   0.32    6 -0.485 -0.011 +0.811 +0.106 +0.055 False
AMZN   30 10     1-3 sessions after earnings    raw  -0.00   3   0.43   3   0.17    6 -0.311 -0.069 +0.442 +0.020 -0.012 False
AMZN    7  5               corr break < -0.3    raw   0.06  14   0.26  10   0.11   24 -0.478 -0.146 +0.759 +0.018 -0.080 False
AMZN    7  5 corr break, no earnings in hold    raw   0.06  14   0.12   9   0.07   23 -0.485 -0.149 +0.775 +0.007 -0.088 False
AMZN    7  5            earnings inside hold hedged   0.26  11  -0.61   8  -0.01   19 -0.498 -0.096 +0.588 -0.003 -0.059 False
AMZN   30 10            earnings inside hold    raw   0.16  12  -0.78   8  -0.03   20 -0.468 -0.160 +0.609 -0.022 -0.083 False
AMZN    7  5                   cheap IV/RV20    raw  -0.28  27  -0.39  16  -0.05   43 -0.487 -0.213 +0.647 -0.027 -0.109 False
AMZN    7  5                     rich IV/HAR    raw    NaN   0  -0.08  59  -0.05   59 -0.499 -0.142 +0.578 -0.032 -0.102 False
AMZN   30 10            earnings inside hold hedged   0.26  12  -0.80   8  -0.06   20 -0.354 -0.052 +0.396 -0.010 -0.047 False
AMZN   30 10            shock day |r| top10%    raw  -0.16  10  -0.98   3  -0.07   13 -0.360 -0.189 +0.498 -0.038 -0.099 False
AMZN    7  5            shock day |r| top10%    raw   0.08  15  -0.39   6  -0.07   21 -0.508 -0.210 +0.603 -0.048 -0.116 False
AMZN   30  5            shock day |r| top10%    raw   0.15  16  -0.92   6  -0.08   22 -0.207 -0.091 +0.319 -0.015 -0.051 False
AMZN   30 10            shock day |r| top10% hedged  -0.14  10  -0.65   3  -0.13   13 -0.243 -0.080 +0.314 -0.010 -0.050 False
AMZN    7  1            earnings inside hold    raw   0.09  12  -0.62   8  -0.13   20 -0.481 -0.100 +0.580 -0.027 -0.071 False
AMZN    7 10 corr break, no earnings in hold    raw  -0.31   6   0.25   5  -0.13   11 -0.521 -0.153 +0.701 -0.030 -0.094 False
AMZN    7  5     1-3 sessions after earnings    raw  -0.63   5   0.23   5  -0.13   10 -0.433 -0.235 +0.671 -0.005 -0.092 False
AMZN    7  1            earnings inside hold hedged   0.09  12  -0.67   8  -0.14   20 -0.478 -0.087 +0.544 -0.029 -0.076 False
AMZN    7  5            shock day |r| top10% hedged  -0.46  15  -0.42   6  -0.15   21 -0.408 -0.071 +0.463 -0.031 -0.084 False
AMZN   30 10                     rich IV/HAR hedged    NaN   0  -0.24  28  -0.16   28 -0.229 -0.036 +0.169 -0.013 -0.050 False
AMZN    7 10            earnings inside hold hedged   0.13  10  -0.79   8  -0.18   18 -0.465 -0.106 +0.496 -0.040 -0.093 False
AMZN    7  5               VIX backwardation hedged  -0.30   4  -0.47   8  -0.19   12 -0.368 -0.064 +0.226 -0.027 -0.091 False
AMZN    7 10                     rich IV/HAR    raw    NaN   0  -0.32  29  -0.20   29 -0.555 -0.140 +0.565 -0.042 -0.116 False
AMZN   30  5 corr break, no earnings in hold    raw  -0.24  14  -0.16   9  -0.21   23 -0.194 -0.081 +0.286 -0.027 -0.058 False
AMZN   30  5     1-3 sessions after earnings    raw  -0.08   6  -0.01   5  -0.21   11 -0.223 -0.142 +0.282 -0.030 -0.073 False
AMZN   30  5            earnings inside hold hedged   0.11  12  -0.78   8  -0.21   20 -0.320 -0.044 +0.315 -0.026 -0.058 False
AMZN    7 10            shock day |r| top10% hedged  -0.14   7  -0.42   3  -0.22   10 -0.408 -0.098 +0.385 -0.033 -0.093 False
AMZN    7 10               corr break < -0.3    raw  -0.31   7   0.08   6  -0.23   13 -0.531 -0.175 +0.661 -0.048 -0.112 False
AMZN    7 10               VIX backwardation hedged   0.22   3  -0.77   4  -0.24    7 -0.405 -0.094 +0.340 -0.030 -0.102 False
AMZN   30 10 corr break, no earnings in hold    raw  -0.62   6   0.27   5  -0.24   11 -0.327 -0.119 +0.319 -0.036 -0.079 False
AMZN    7 10               VIX backwardation    raw  -0.03   3  -1.03   4  -0.26    7 -0.652 -0.274 +0.712 -0.140 -0.225 False
AMZN    7 10                     rich IV/HAR hedged    NaN   0  -0.41  29  -0.26   29 -0.362 -0.066 +0.218 -0.039 -0.098 False
AMZN   30 10               VIX backwardation hedged   0.58   3  -0.93   4  -0.26    7 -0.263 -0.072 +0.215 -0.035 -0.072 False
AMZN    7 10                   cheap IV/RV20    raw  -0.50  16  -0.62   9  -0.28   25 -0.601 -0.257 +0.593 -0.110 -0.177 False
AMZN   30 10               corr break < -0.3 hedged  -0.41   7  -0.04   6  -0.29   13 -0.216 +0.005 +0.145 -0.018 -0.032 False
AMZN   30 10                     VIX 5d jump hedged  -0.19  14  -0.89   9  -0.30   23 -0.262 -0.071 +0.178 -0.038 -0.078 False
AMZN    7 10               corr break < -0.3 hedged  -0.24   7  -0.39   6  -0.30   13 -0.317 -0.048 +0.276 -0.041 -0.067 False
AMZN   30  5               corr break < -0.3    raw  -0.20  14  -0.41  10  -0.32   24 -0.195 -0.081 +0.295 -0.023 -0.057 False
AMZN    7  5               corr break < -0.3 hedged  -0.31  14  -0.09  10  -0.32   24 -0.332 -0.102 +0.378 -0.037 -0.082 False
AMZN    7 10     1-3 sessions after earnings hedged  -0.30   3  -0.57   3  -0.33    6 -0.365 -0.078 +0.238 -0.075 -0.101 False
AMZN   30 10     1-3 sessions after earnings hedged  -0.46   3  -0.43   3  -0.34    6 -0.271 -0.072 +0.171 -0.057 -0.080 False
AMZN   30 10               corr break < -0.3    raw  -0.48   7  -0.23   6  -0.36   13 -0.342 -0.128 +0.312 -0.053 -0.096 False
AMZN    7 10                     VIX 5d jump hedged  -0.42  13  -0.93   9  -0.37   22 -0.423 -0.109 +0.276 -0.071 -0.136 False
AMZN    7 10            earnings inside hold    raw  -0.27  10  -0.67   8  -0.38   18 -0.689 -0.246 +0.608 -0.100 -0.181 False
AMZN    7  5                     rich IV/HAR hedged    NaN   0  -0.60  59  -0.38   59 -0.376 -0.081 +0.320 -0.036 -0.081 False
AMZN    7  5                    rich IV/RV20 hedged  -0.11  24  -0.82  20  -0.39   44 -0.341 -0.075 +0.303 -0.039 -0.080 False
AMZN   30  5            shock day |r| top10% hedged  -0.61  16  -0.95   6  -0.40   22 -0.186 -0.051 +0.163 -0.033 -0.060 False
AMZN   30  5            earnings inside hold    raw  -0.10  12  -1.00   8  -0.41   20 -0.384 -0.133 +0.379 -0.060 -0.100 False
AMZN   30 10                     rich IV/HAR    raw    NaN   0  -0.67  28  -0.42   28 -0.358 -0.099 +0.313 -0.036 -0.084 False
AMZN    7  5 corr break, no earnings in hold hedged  -0.31  14  -0.83   9  -0.43   23 -0.337 -0.124 +0.278 -0.060 -0.103 False
AMZN   30 10                   cheap IV/RV20    raw  -0.72  17  -0.29   9  -0.44   26 -0.343 -0.165 +0.326 -0.072 -0.118 False
AMZN    7 10       cheap IV/HAR + |r| top20%    raw  -0.38   0  -0.71   1  -0.45    1 -0.642 -0.271 +0.422 -0.197 -0.292 False
AMZN   30 10       cheap IV/HAR + |r| top20% hedged  -0.58   0  -0.71   1  -0.45    1 -0.288 -0.134 +0.001 -0.136 -0.157 False
AMZN   30 10       cheap IV/HAR + |r| top20%    raw  -0.53   0  -0.71   1  -0.45    1 -0.345 -0.188 +0.360 -0.090 -0.152 False
AMZN    7 10       cheap IV/HAR + |r| top20% hedged  -0.58   0  -0.71   1  -0.45    1 -0.518 -0.240 -0.006 -0.224 -0.255 False
AMZN   30  5                     rich IV/HAR    raw    NaN   0  -0.71  52  -0.45   52 -0.223 -0.053 +0.174 -0.035 -0.061 False
AMZN    7  5                     VIX 5d jump hedged  -0.84  27  -0.12  18  -0.45   45 -0.358 -0.112 +0.250 -0.056 -0.111 False
AMZN    7  5            earnings inside hold    raw  -0.19  11  -0.98   8  -0.45   19 -0.648 -0.189 +0.578 -0.097 -0.164 False
AMZN    7 10            shock day |r| top10%    raw  -0.45   7  -0.88   3  -0.45   10 -0.612 -0.315 +0.582 -0.139 -0.217 False
AMZN    7 10 corr break, no earnings in hold hedged  -0.38   6  -0.72   5  -0.46   11 -0.332 -0.078 +0.242 -0.074 -0.102 False
AMZN   30 10                     VIX 5d jump    raw  -0.45  14  -0.32   9  -0.47   23 -0.397 -0.169 +0.442 -0.073 -0.129 False
AMZN   30 10               VIX backwardation    raw  -0.58   3  -1.14   4  -0.47    7 -0.372 -0.193 +0.156 -0.109 -0.167 False
AMZN    7  5               VIX backwardation    raw  -0.35   4  -0.55   8  -0.48   12 -0.495 -0.148 +0.392 -0.101 -0.148 False
AMZN   30  1            earnings inside hold hedged  -0.29  12  -0.87   8  -0.48   20 -0.292 -0.091 +0.251 -0.057 -0.085 False
AMZN   30  1            earnings inside hold    raw  -0.30  12  -0.87   8  -0.48   20 -0.302 -0.075 +0.294 -0.056 -0.081 False
AMZN   30  5               VIX backwardation hedged  -0.38   4  -0.62   8  -0.49   12 -0.236 -0.053 +0.121 -0.035 -0.067 False
AMZN    7 10                     VIX 5d jump    raw  -0.66  13  -0.41   9  -0.53   22 -0.637 -0.276 +0.473 -0.137 -0.211 False
AMZN   30 10 corr break, no earnings in hold hedged  -0.52   6  -0.42   5  -0.54   11 -0.228 -0.023 +0.107 -0.042 -0.056 False
AMZN   30  5               corr break < -0.3 hedged  -0.77  14  -0.23  10  -0.55   24 -0.176 -0.057 +0.165 -0.032 -0.048 False
AMZN   30  5                     rich IV/HAR hedged    NaN   0  -0.89  52  -0.56   52 -0.170 -0.042 +0.132 -0.026 -0.047 False
AMZN    7  5     1-3 sessions after earnings hedged  -0.99   5  -0.09   5  -0.56   10 -0.408 -0.137 +0.323 -0.105 -0.140 False
AMZN    7 10                   cheap IV/RV20 hedged  -0.69  16  -0.36   9  -0.57   25 -0.336 -0.056 +0.235 -0.060 -0.085 False
AMZN   30  5                   cheap IV/RV20    raw  -0.69  32  -0.20  19  -0.57   51 -0.202 -0.095 +0.231 -0.032 -0.066 False
AMZN    7  5                     VIX 5d jump    raw  -0.65  27  -0.71  18  -0.60   45 -0.500 -0.245 +0.476 -0.111 -0.182 False
AMZN   30  5               VIX backwardation    raw  -0.40   4  -0.87   8  -0.61   12 -0.280 -0.073 +0.183 -0.064 -0.085 False
AMZN    7  5                   cheap IV/RV20 hedged  -1.45  27  -0.26  16  -0.62   43 -0.316 -0.077 +0.231 -0.052 -0.083 False
AMZN   30  5       cheap IV/HAR + |r| top20%    raw  -0.70   1  -0.71   1  -0.63    2 -0.208 -0.111 +0.008 -0.088 -0.123 False
AMZN    7  5                    rich IV/RV20    raw  -0.35  24  -0.72  20  -0.63   44 -0.501 -0.098 +0.430 -0.072 -0.125 False
AMZN   30 10                   cheap IV rank    raw  -0.54  26  -0.99  20  -0.66   46 -0.364 -0.168 +0.398 -0.071 -0.118 False
AMZN   30  5     1-3 sessions after earnings hedged  -0.58   6  -0.61   5  -0.72   11 -0.244 -0.106 +0.161 -0.078 -0.097 False
AMZN   30 10                   cheap IV/RV20 hedged  -0.93  17  -0.38   9  -0.72   26 -0.228 -0.055 +0.144 -0.045 -0.064 False
AMZN    7  5       cheap IV/HAR + |r| top20% hedged  -0.93   3  -0.53   0  -0.73    3 -0.484 -0.255 +0.076 -0.217 -0.251 False
AMZN    7 10                    rich IV/RV20 hedged  -0.24   8  -1.23  14  -0.73   22 -0.423 -0.111 +0.195 -0.100 -0.143 False
AMZN    7  5                   cheap IV rank    raw  -0.18  66  -1.51  69  -0.73  135 -0.507 -0.235 +0.605 -0.072 -0.147 False
AMZN   30  5                     VIX 5d jump hedged  -0.90  27  -0.54  18  -0.74   45 -0.215 -0.065 +0.114 -0.048 -0.078 False
AMZN   30  5 corr break, no earnings in hold hedged  -0.77  14  -0.73   9  -0.75   23 -0.177 -0.068 +0.134 -0.043 -0.057 False
AMZN    7  5       cheap IV/HAR + |r| top20%    raw  -0.85   3  -0.73   0  -0.75    3 -0.532 -0.172 +0.259 -0.148 -0.228 False
AMZN   30 10                             all    raw  -0.81  73  -1.27  49  -0.78  122 -0.366 -0.140 +0.409 -0.056 -0.108 False
AMZN    7  1               VIX backwardation hedged  -1.83  16  -0.37  38  -0.80   54 -0.224 -0.102 +0.185 -0.051 -0.085 False
AMZN    7  1               VIX backwardation    raw  -1.79  16  -0.37  38  -0.80   54 -0.223 -0.101 +0.158 -0.050 -0.082 False
AMZN    7  1               corr break < -0.3    raw  -0.65  76  -1.50  49  -0.82  125 -0.192 -0.086 +0.174 -0.034 -0.066 False
AMZN   30 10                    rich IV/RV20    raw  -0.85  10  -0.81  18  -0.83   28 -0.398 -0.102 +0.235 -0.084 -0.119 False
AMZN    7  1               corr break < -0.3 hedged  -0.63  76  -1.55  49  -0.83  125 -0.184 -0.083 +0.156 -0.034 -0.067 False
AMZN   30  5                    rich IV/RV20    raw  -0.34  19  -1.87  36  -0.86   55 -0.253 -0.070 +0.135 -0.051 -0.077 False
AMZN   30  5       cheap IV/HAR + |r| top20% hedged  -0.96   1  -0.71   1  -0.86    2 -0.208 -0.154 -0.002 -0.132 -0.149 False
AMZN    7  1 corr break, no earnings in hold    raw  -0.65  76  -1.75  48  -0.87  124 -0.193 -0.088 +0.148 -0.036 -0.068 False
AMZN    7 10                   cheap IV rank    raw  -0.41  26  -1.43  27  -0.87   53 -0.585 -0.271 +0.676 -0.119 -0.189 False
AMZN    7  1 corr break, no earnings in hold hedged  -0.63  76  -1.81  48  -0.88  124 -0.184 -0.083 +0.147 -0.036 -0.070 False
AMZN   30 10                    rich IV/RV20 hedged  -0.66  10  -1.16  18  -0.89   28 -0.271 -0.060 +0.110 -0.065 -0.086 False
AMZN   30 10                    cheap IV/HAR    raw  -0.74  15  -1.55   7  -0.92   22 -0.335 -0.200 +0.228 -0.118 -0.163 False
AMZN   30  5                     VIX 5d jump    raw  -0.88  27  -0.99  18  -0.92   45 -0.274 -0.098 +0.168 -0.069 -0.100 False
AMZN    7 10                             all    raw  -1.00  67  -1.38  49  -0.92  116 -0.609 -0.238 +0.610 -0.109 -0.181 False
AMZN    7 10                    rich IV/RV20    raw  -1.11   8  -0.81  14  -0.94   22 -0.622 -0.197 +0.322 -0.167 -0.221 False
AMZN    7 10                    cheap IV/HAR    raw  -0.72  13  -1.61   9  -0.98   22 -0.588 -0.326 +0.334 -0.214 -0.270 False
AMZN    7  1     1-3 sessions after earnings hedged  -0.66  36  -1.70  24  -0.99   60 -0.199 -0.089 +0.131 -0.049 -0.075 False
AMZN    7  5                             all    raw  -0.66 145  -1.30  99  -1.02  244 -0.511 -0.194 +0.577 -0.066 -0.139 False
AMZN    7  1     1-3 sessions after earnings    raw  -0.77  36  -1.65  24  -1.06   60 -0.195 -0.092 +0.120 -0.050 -0.075 False
AMZN    7  1                    rich IV/RV20    raw  -0.76 121  -1.96  95  -1.17  216 -0.163 -0.033 +0.107 -0.027 -0.050 False
AMZN   30  5                   cheap IV/RV20 hedged  -1.43  32  -0.85  19  -1.18   51 -0.163 -0.054 +0.088 -0.043 -0.058 False
AMZN   30 10                             all hedged  -1.26  73  -1.23  49  -1.20  122 -0.254 -0.064 +0.158 -0.047 -0.075 False
AMZN    7  1            shock day |r| top10%    raw  -1.29  73  -1.13  28  -1.21  101 -0.231 -0.101 +0.202 -0.055 -0.088 False
AMZN    7  1                    rich IV/RV20 hedged  -0.84 121  -2.17  95  -1.28  216 -0.165 -0.034 +0.103 -0.030 -0.052 False
AMZN    7  1            shock day |r| top10% hedged  -1.33  73  -1.36  28  -1.30  101 -0.228 -0.101 +0.198 -0.058 -0.092 False
AMZN    7 10                             all hedged  -1.34  67  -1.51  49  -1.30  116 -0.387 -0.098 +0.228 -0.081 -0.123 False
AMZN    7  5                    cheap IV/HAR    raw  -1.06  35  -1.39  15  -1.31   50 -0.496 -0.275 +0.305 -0.159 -0.224 False
AMZN    7 10                    cheap IV/HAR hedged  -1.29  13  -1.52   9  -1.33   22 -0.396 -0.178 +0.067 -0.166 -0.196 False
AMZN   30  5                    rich IV/RV20 hedged  -1.08  19  -1.87  36  -1.38   55 -0.177 -0.051 +0.077 -0.053 -0.067 False
AMZN    7  1                     rich IV/HAR    raw    NaN   0  -2.23 274  -1.41  274 -0.174 -0.064 +0.123 -0.032 -0.060 False
AMZN   30 10                    cheap IV/HAR hedged  -1.48  15  -1.41   7  -1.43   22 -0.267 -0.124 +0.039 -0.117 -0.133 False
AMZN   30  5                   cheap IV rank    raw  -1.29  50  -1.81  41  -1.47   91 -0.209 -0.109 +0.149 -0.059 -0.087 False
AMZN   30  5                    cheap IV/HAR    raw  -1.30  30  -2.29  12  -1.53   42 -0.200 -0.114 +0.058 -0.086 -0.111 False
AMZN    7 10                   cheap IV rank hedged  -1.38  26  -1.86  27  -1.54   53 -0.384 -0.108 +0.152 -0.114 -0.145 False
AMZN   30  1               VIX backwardation hedged  -1.96  16  -1.56  38  -1.56   54 -0.146 -0.054 +0.048 -0.057 -0.071 False
AMZN    7  1                     rich IV/HAR hedged    NaN   0  -2.48 274  -1.56  274 -0.169 -0.069 +0.134 -0.034 -0.061 False
AMZN    7  5                             all hedged  -1.40 145  -1.62  99  -1.59  244 -0.373 -0.092 +0.254 -0.062 -0.102 False
AMZN    7  5                    cheap IV/HAR hedged  -1.33  35  -1.62  15  -1.59   50 -0.389 -0.162 +0.203 -0.121 -0.150 False
AMZN   30 10                   cheap IV rank hedged  -1.75  26  -1.24  20  -1.64   46 -0.259 -0.093 +0.124 -0.079 -0.098 False
AMZN   30  1               VIX backwardation    raw  -1.95  16  -1.72  38  -1.67   54 -0.137 -0.049 +0.040 -0.057 -0.068 False
AMZN   30  5                             all    raw  -1.62 148  -1.79  99  -1.67  247 -0.220 -0.085 +0.192 -0.045 -0.075 False
AMZN   30  1       cheap IV/HAR + |r| top20%    raw  -1.92  20  -1.33   4  -1.70   24 -0.100 -0.060 -0.003 -0.056 -0.065 False
AMZN   30  1       cheap IV/HAR + |r| top20% hedged  -1.99  20  -1.31   4  -1.74   24 -0.100 -0.057 -0.005 -0.056 -0.063 False
AMZN   30  1            shock day |r| top10%    raw  -1.74  73  -2.02  28  -1.77  101 -0.136 -0.057 +0.071 -0.043 -0.059 False
AMZN   30  1     1-3 sessions after earnings hedged  -1.63  36  -2.06  24  -1.81   60 -0.155 -0.038 +0.016 -0.056 -0.067 False
AMZN   30  1            shock day |r| top10% hedged  -1.83  73  -1.95  28  -1.82  101 -0.125 -0.056 +0.048 -0.044 -0.060 False
AMZN    7  5                   cheap IV rank hedged  -1.29  66  -2.08  69  -1.82  135 -0.381 -0.102 +0.228 -0.086 -0.119 False
AMZN    7  1       cheap IV/HAR + |r| top20%    raw  -2.05  21  -1.44   5  -1.82   26 -0.165 -0.111 +0.007 -0.093 -0.107 False
AMZN   30  1     1-3 sessions after earnings    raw  -1.71  36  -2.03  24  -1.83   60 -0.159 -0.042 +0.015 -0.057 -0.068 False
AMZN   30  5                    cheap IV/HAR hedged  -1.88  30  -1.90  12  -1.83   42 -0.185 -0.099 +0.068 -0.079 -0.092 False
AMZN    7  1                   cheap IV/RV20    raw  -2.30 145  -1.28  89  -1.88  234 -0.197 -0.084 +0.162 -0.046 -0.072 False
AMZN    7  1       cheap IV/HAR + |r| top20% hedged  -2.16  21  -1.49   5  -1.92   26 -0.159 -0.113 -0.006 -0.097 -0.110 False
AMZN    7  1                   cheap IV/RV20 hedged  -2.15 145  -1.63  89  -1.95  234 -0.195 -0.083 +0.154 -0.047 -0.072 False
AMZN   30  5                   cheap IV rank hedged  -2.27  50  -2.12  41  -2.11   91 -0.185 -0.079 +0.089 -0.060 -0.075 False
AMZN    7  1                     VIX 5d jump hedged  -2.53 123  -1.63  89  -2.16  212 -0.228 -0.094 +0.113 -0.062 -0.090 False
AMZN    7  1                     VIX 5d jump    raw  -2.61 123  -1.70  89  -2.24  212 -0.229 -0.095 +0.124 -0.063 -0.090 False
AMZN   30  5                             all hedged  -2.27 148  -2.27  99  -2.30  247 -0.181 -0.057 +0.110 -0.044 -0.064 False
AMZN   30  1               corr break < -0.3    raw  -2.37  76  -2.76  49  -2.35  125 -0.105 -0.050 +0.055 -0.045 -0.056 False
AMZN   30  1 corr break, no earnings in hold    raw  -2.37  76  -2.89  48  -2.37  124 -0.105 -0.050 +0.051 -0.046 -0.057 False
AMZN   30  1               corr break < -0.3 hedged  -2.38  76  -3.04  49  -2.39  125 -0.108 -0.046 +0.039 -0.045 -0.056 False
AMZN   30  1 corr break, no earnings in hold hedged  -2.38  76  -3.28  48  -2.43  124 -0.109 -0.048 +0.032 -0.046 -0.057 False
AMZN    7  1                    cheap IV/HAR    raw  -2.71 176  -3.65  78  -2.96  254 -0.171 -0.080 +0.092 -0.054 -0.074 False
AMZN    7  1                    cheap IV/HAR hedged  -2.81 176  -3.73  78  -3.04  254 -0.165 -0.079 +0.083 -0.054 -0.074 False
AMZN   30  1                     rich IV/HAR hedged    NaN   0  -5.02 256  -3.10  256 -0.094 -0.032 +0.031 -0.033 -0.042 False
AMZN   30  1                     rich IV/HAR    raw    NaN   0  -5.22 256  -3.22  256 -0.093 -0.033 +0.031 -0.033 -0.041 False
AMZN   30  1                     VIX 5d jump hedged  -3.89 123  -3.20  89  -3.62  212 -0.136 -0.057 +0.025 -0.055 -0.067 False
AMZN    7  1                   cheap IV rank    raw  -3.12 382  -4.78 381  -3.77  763 -0.187 -0.085 +0.138 -0.049 -0.075 False
AMZN   30  1                    rich IV/RV20    raw  -2.92 104  -5.06 166  -3.82  270 -0.102 -0.031 +0.013 -0.037 -0.044 False
AMZN   30  1                     VIX 5d jump    raw  -4.08 123  -3.47  89  -3.84  212 -0.133 -0.056 +0.023 -0.055 -0.066 False
AMZN   30  1                    cheap IV/HAR    raw  -4.07 152  -3.68  58  -3.86  210 -0.093 -0.044 +0.020 -0.041 -0.049 False
AMZN   30  1                   cheap IV/RV20 hedged  -4.19 159  -3.35 106  -3.86  265 -0.112 -0.046 +0.035 -0.044 -0.054 False
AMZN   30  1                   cheap IV/RV20    raw  -4.34 159  -3.13 106  -3.89  265 -0.105 -0.046 +0.035 -0.044 -0.053 False
AMZN    7  1                             all    raw  -3.77 740  -4.20 501  -3.92 1241 -0.189 -0.075 +0.141 -0.042 -0.070 False
AMZN   30  1                    rich IV/RV20 hedged  -3.01 104  -5.21 166  -3.93  270 -0.102 -0.032 +0.021 -0.039 -0.046 False
AMZN   30  1                    cheap IV/HAR hedged  -4.11 152  -4.10  58  -3.98  210 -0.091 -0.042 +0.010 -0.041 -0.049 False
AMZN    7  1                   cheap IV rank hedged  -3.17 382  -5.39 381  -4.00  763 -0.183 -0.084 +0.125 -0.050 -0.076 False
AMZN    7  1                             all hedged  -3.81 740  -4.73 501  -4.12 1241 -0.188 -0.075 +0.131 -0.043 -0.070 False
AMZN   30  1                   cheap IV rank    raw  -5.38 255  -6.47 219  -5.74  474 -0.103 -0.046 +0.031 -0.040 -0.048 False
AMZN   30  1                   cheap IV rank hedged  -5.49 255  -7.05 219  -6.00  474 -0.101 -0.044 +0.020 -0.041 -0.049 False
AMZN   30  1                             all hedged  -9.35 741  -9.17 501  -9.22 1242 -0.112 -0.044 +0.026 -0.042 -0.052 False
AMZN   30  1                             all    raw  -9.40 741  -9.23 501  -9.26 1242 -0.109 -0.043 +0.027 -0.042 -0.051 False
```
