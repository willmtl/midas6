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
NVDA 15:50 NBBO, 1502 sessions; Sharpe annualized on h-session blocks (cash when off); pass (Sharpe >= 3 both halves): 0 of 168
  tk  dte  h                          signal    leg    sh1  n1    sh2  n2     sh    n    q10    q50    q90   mean   trim  pass
NVDA    7 10                     rich IV/HAR    raw   0.01   9   0.63  11   0.41   20 -0.583 -0.094 +1.111 +0.089 +0.002 False
NVDA    7 10                   cheap IV rank    raw   0.12  28   0.53  16   0.35   44 -0.590 -0.126 +1.028 +0.073 -0.045 False
NVDA    7 10                   cheap IV/RV20    raw   0.27  15   0.38   7   0.33   22 -0.558 -0.048 +0.905 +0.094 -0.005 False
NVDA    7  5                   cheap IV rank    raw  -0.07  71   0.61  44   0.30  115 -0.497 -0.152 +0.872 +0.043 -0.052 False
NVDA   30 10                             all    raw   0.50  74  -0.18  47   0.29  121 -0.367 -0.096 +0.546 +0.026 -0.045 False
NVDA   30 10                     rich IV/HAR    raw  -0.48   9   0.72  12   0.28   21 -0.386 -0.061 +0.728 +0.063 -0.000 False
NVDA    7  5       cheap IV/HAR + |r| top20%    raw  -0.12   1   0.29   8   0.23    9 -0.506 -0.305 +0.894 +0.031 -0.063 False
NVDA   30 10            earnings inside hold    raw   0.43  12  -0.20   8   0.22   20 -0.465 -0.146 +0.891 +0.053 -0.035 False
NVDA    7  5                   cheap IV/RV20    raw  -0.10  32   0.54  18   0.21   50 -0.487 -0.131 +0.817 +0.036 -0.052 False
NVDA   30 10                   cheap IV rank    raw  -0.02  27   0.37  12   0.20   39 -0.366 -0.091 +0.528 +0.033 -0.042 False
NVDA    7 10                             all    raw   0.30  70  -0.03  47   0.15  117 -0.593 -0.156 +0.825 +0.011 -0.085 False
NVDA   30 10                   cheap IV/RV20    raw   0.29  15  -0.12   8   0.14   23 -0.357 -0.074 +0.612 +0.030 -0.027 False
NVDA   30 10                    rich IV/RV20    raw   0.22  13  -0.58   9   0.08   22 -0.372 -0.116 +0.543 +0.003 -0.084 False
NVDA   30  5                     rich IV/HAR    raw  -1.17  18   0.69  23   0.01   41 -0.198 -0.049 +0.269 +0.000 -0.037 False
NVDA    7  5                     rich IV/HAR    raw  -0.45  19   0.06  22  -0.10   41 -0.473 -0.144 +0.616 -0.010 -0.086 False
NVDA    7  5       cheap IV/HAR + |r| top20% hedged  -0.58   1   0.15   8  -0.11    9 -0.381 -0.106 +0.471 -0.027 -0.081 False
NVDA    7  5                             all    raw  -0.28 147   0.13  97  -0.11  244 -0.500 -0.162 +0.687 -0.005 -0.090 False
NVDA    7 10            earnings inside hold    raw  -0.03  10  -0.26   8  -0.14   18 -0.694 -0.239 +0.763 -0.058 -0.158 False
NVDA   30  5            earnings inside hold    raw   0.14  12  -0.79   8  -0.16   20 -0.341 -0.144 +0.336 -0.033 -0.106 False
NVDA   30  5                   cheap IV/RV20    raw  -0.54  31   0.20  22  -0.18   53 -0.229 -0.076 +0.245 -0.018 -0.053 False
NVDA   30 10       cheap IV/HAR + |r| top20%    raw  -0.31   2  -0.41   2  -0.18    4 -0.383 -0.107 +0.325 -0.019 -0.078 False
NVDA   30  5                   cheap IV rank    raw  -0.76  55   0.66  24  -0.21   79 -0.209 -0.072 +0.281 -0.009 -0.047 False
NVDA    7 10       cheap IV/HAR + |r| top20%    raw  -0.39   0  -0.30   2  -0.22    2 -0.582 -0.146 +0.687 -0.026 -0.127 False
NVDA   30  1            earnings inside hold    raw   0.04  12  -1.03   8  -0.23   20 -0.271 -0.117 +0.217 -0.038 -0.103 False
NVDA   30  5                    cheap IV/HAR    raw   0.17  20  -0.87  65  -0.24   85 -0.224 -0.078 +0.237 -0.014 -0.056 False
NVDA    7  5            earnings inside hold hedged  -0.01  12  -1.56   8  -0.25   20 -0.537 -0.247 +0.204 -0.122 -0.218 False
NVDA   30 10       cheap IV/HAR + |r| top20% hedged  -0.25   2  -0.44   2  -0.27    4 -0.251 -0.095 +0.225 -0.018 -0.070 False
NVDA   30 10                    rich IV/RV20 hedged  -0.06  13  -0.90   9  -0.28   22 -0.341 -0.081 +0.221 -0.036 -0.089 False
NVDA   30 10            shock day |r| top10%    raw  -0.26   5  -0.58   4  -0.28    9 -0.383 -0.158 +0.491 -0.046 -0.102 False
NVDA    7 10               VIX backwardation    raw  -0.54   1  -0.15   4  -0.30    5 -0.652 -0.262 +0.606 -0.095 -0.168 False
NVDA   30 10                    cheap IV/HAR hedged   0.05  10  -0.58  31  -0.30   41 -0.280 -0.084 +0.164 -0.029 -0.090 False
NVDA   30 10                    cheap IV/HAR    raw   0.22  10  -1.14  31  -0.30   41 -0.394 -0.137 +0.399 -0.032 -0.098 False
NVDA    7 10            shock day |r| top10%    raw  -0.55   5  -0.56   4  -0.31    9 -0.632 -0.305 +0.722 -0.066 -0.153 False
NVDA   30 10                     VIX 5d jump    raw  -0.18  12  -0.53   9  -0.31   21 -0.384 -0.099 +0.393 -0.043 -0.079 False
NVDA    7  1       cheap IV/HAR + |r| top20%    raw   0.17   9  -0.67  40  -0.31   49 -0.175 -0.086 +0.293 -0.021 -0.060 False
NVDA    7 10                     VIX 5d jump    raw  -0.24  12  -0.40   9  -0.32   21 -0.627 -0.157 +0.526 -0.074 -0.131 False
NVDA   30  5       cheap IV/HAR + |r| top20%    raw   0.25   3  -0.76   9  -0.33   12 -0.255 -0.059 +0.271 +0.001 -0.042 False
NVDA   30  1            earnings inside hold hedged  -0.04  12  -1.19   8  -0.33   20 -0.261 -0.100 +0.151 -0.049 -0.107 False
NVDA   30  5            earnings inside hold hedged   0.05  12  -1.37   8  -0.34   20 -0.337 -0.127 +0.173 -0.056 -0.121 False
NVDA    7  5     1-3 sessions after earnings    raw  -0.57   6  -0.33   2  -0.34    8 -0.477 -0.267 +0.496 -0.083 -0.153 False
NVDA    7  1            earnings inside hold    raw  -0.04  12  -1.13   8  -0.35   20 -0.506 -0.221 +0.483 -0.093 -0.195 False
NVDA    7 10       cheap IV/HAR + |r| top20% hedged  -0.58   0  -0.55   2  -0.35    2 -0.348 -0.150 +0.397 -0.042 -0.135 False
NVDA   30 10                     VIX 5d jump hedged  -0.45  12  -0.13   9  -0.36   21 -0.228 -0.059 +0.193 -0.026 -0.063 False
NVDA    7  5                    cheap IV/HAR    raw  -0.46  18  -0.03  55  -0.36   73 -0.499 -0.207 +0.768 -0.025 -0.104 False
NVDA   30  5                             all    raw  -0.37 149  -0.37  97  -0.37  246 -0.217 -0.070 +0.258 -0.012 -0.051 False
NVDA   30 10            earnings inside hold hedged   0.11  12  -1.39   8  -0.37   20 -0.371 -0.112 +0.146 -0.064 -0.123 False
NVDA    7 10                     VIX 5d jump hedged  -0.48  12  -0.25   9  -0.38   21 -0.380 -0.061 +0.322 -0.041 -0.094 False
NVDA    7 10            shock day |r| top10% hedged  -0.49   5  -0.45   4  -0.38    9 -0.376 -0.099 +0.257 -0.084 -0.116 False
NVDA    7  1       cheap IV/HAR + |r| top20% hedged   0.16   9  -0.77  40  -0.39   49 -0.170 -0.091 +0.255 -0.025 -0.062 False
NVDA   30 10               VIX backwardation    raw  -0.51   1  -0.47   4  -0.39    5 -0.420 -0.174 +0.321 -0.094 -0.136 False
NVDA    7  1            earnings inside hold hedged  -0.10  12  -1.21   8  -0.42   20 -0.507 -0.216 +0.416 -0.105 -0.200 False
NVDA    7  1     1-3 sessions after earnings    raw  -1.35  36   0.14  24  -0.45   60 -0.193 -0.071 +0.105 -0.031 -0.076 False
NVDA    7 10               VIX backwardation hedged   0.02   1  -0.89   4  -0.46    5 -0.262 -0.145 +0.121 -0.103 -0.131 False
NVDA   30 10                     rich IV/HAR hedged  -1.08   9   0.26  12  -0.46   21 -0.322 -0.058 +0.269 -0.050 -0.074 False
NVDA   30 10            shock day |r| top10% hedged  -0.41   5  -0.71   4  -0.46    9 -0.239 -0.049 +0.192 -0.044 -0.065 False
NVDA    7 10                     rich IV/HAR hedged  -1.04   9   0.06  11  -0.47   20 -0.438 -0.118 +0.378 -0.066 -0.109 False
NVDA   30  5       cheap IV/HAR + |r| top20% hedged  -0.31   3  -0.74   9  -0.48   12 -0.208 -0.071 +0.145 -0.017 -0.060 False
NVDA   30 10                   cheap IV rank hedged  -1.22  27   0.28  12  -0.48   39 -0.233 -0.069 +0.133 -0.034 -0.074 False
NVDA    7  1     1-3 sessions after earnings hedged  -1.43  36   0.12  24  -0.48   60 -0.195 -0.075 +0.132 -0.033 -0.077 False
NVDA    7  5               VIX backwardation    raw  -0.91   1  -0.62   7  -0.49    8 -0.569 -0.194 +0.343 -0.130 -0.177 False
NVDA   30  5            shock day |r| top10%    raw  -0.59  11  -0.36   9  -0.49   20 -0.246 -0.091 +0.183 -0.053 -0.077 False
NVDA    7  5            earnings inside hold    raw  -0.24  12  -0.62   8  -0.50   20 -0.599 -0.250 +0.504 -0.091 -0.187 False
NVDA   30  5                    rich IV/RV20    raw  -0.29  22  -0.74  24  -0.50   46 -0.252 -0.069 +0.199 -0.026 -0.072 False
NVDA    7  5            shock day |r| top10%    raw  -0.62  11  -0.31   9  -0.50   20 -0.559 -0.269 +0.492 -0.122 -0.178 False
NVDA    7 10                   cheap IV/RV20 hedged  -0.36  15  -0.61   7  -0.50   22 -0.298 -0.088 +0.253 -0.045 -0.086 False
NVDA    7  5                    rich IV/RV20    raw  -0.36  23  -0.88  21  -0.51   44 -0.524 -0.176 +0.423 -0.083 -0.169 False
NVDA    7  5            shock day |r| top10% hedged  -0.93  11  -0.58   9  -0.52   20 -0.380 -0.082 +0.240 -0.085 -0.114 False
NVDA   30  5                    cheap IV/HAR hedged  -0.10  20  -1.08  65  -0.54   85 -0.185 -0.065 +0.114 -0.027 -0.064 False
NVDA    7  5                     VIX 5d jump hedged  -0.90  25  -0.43  17  -0.55   42 -0.444 -0.096 +0.273 -0.063 -0.104 False
NVDA    7 10                   cheap IV rank hedged  -1.12  28   0.29  16  -0.55   44 -0.347 -0.090 +0.232 -0.046 -0.101 False
NVDA    7 10     1-3 sessions after earnings hedged  -0.45   1  -0.71   1  -0.56    2 -0.312 -0.083 +0.139 -0.100 -0.120 False
NVDA   30 10               VIX backwardation hedged  -0.10   1  -1.02   4  -0.56    5 -0.218 -0.094 +0.077 -0.085 -0.104 False
NVDA   30 10     1-3 sessions after earnings    raw  -0.58   1  -0.71   1  -0.57    2 -0.366 -0.240 +0.271 -0.146 -0.182 False
NVDA    7 10                    cheap IV/HAR hedged  -1.28   7  -0.48  30  -0.59   37 -0.418 -0.139 +0.155 -0.080 -0.159 False
NVDA    7 10     1-3 sessions after earnings    raw  -0.52   1  -0.71   1  -0.59    2 -0.559 -0.386 +0.463 -0.213 -0.272 False
NVDA    7 10                    rich IV/RV20    raw  -0.23  11  -0.96   7  -0.59   18 -0.647 -0.258 +0.448 -0.138 -0.235 False
NVDA   30 10 corr break, no earnings in hold hedged  -0.81   2  -0.38   3  -0.59    5 -0.236 -0.098 +0.059 -0.083 -0.106 False
NVDA   30  5            shock day |r| top10% hedged  -0.89  11  -0.25   9  -0.59   20 -0.188 -0.033 +0.100 -0.038 -0.051 False
NVDA    7 10                    cheap IV/HAR    raw  -0.72   7  -0.53  30  -0.59   37 -0.609 -0.254 +0.656 -0.099 -0.178 False
NVDA   30 10               corr break < -0.3 hedged  -0.76   3  -0.38   3  -0.59    6 -0.234 -0.095 +0.096 -0.071 -0.092 False
NVDA   30  5                     rich IV/HAR hedged  -1.47  18   0.24  23  -0.59   41 -0.184 -0.033 +0.140 -0.031 -0.051 False
NVDA    7  1               VIX backwardation    raw  -1.44  17  -0.24  36  -0.60   53 -0.175 -0.055 +0.102 -0.029 -0.056 False
NVDA   30 10               corr break < -0.3    raw  -0.28   3  -1.27   3  -0.60    6 -0.370 -0.225 +0.316 -0.122 -0.173 False
NVDA   30 10     1-3 sessions after earnings hedged  -0.58   1  -0.71   1  -0.62    2 -0.233 -0.081 +0.086 -0.072 -0.088 False
NVDA    7 10               corr break < -0.3 hedged  -0.72   3  -0.65   3  -0.62    6 -0.419 -0.132 +0.137 -0.124 -0.150 False
NVDA    7 10               corr break < -0.3    raw  -0.65   3  -1.29   3  -0.62    6 -0.624 -0.357 +0.441 -0.241 -0.305 False
NVDA    7  5               VIX backwardation hedged  -0.54   1  -0.88   7  -0.62    8 -0.324 -0.126 +0.143 -0.094 -0.130 False
NVDA    7  5                    rich IV/RV20 hedged  -0.28  23  -1.34  21  -0.63   44 -0.438 -0.130 +0.202 -0.075 -0.143 False
NVDA   30 10                   cheap IV/RV20 hedged  -0.55  15  -0.54   8  -0.63   23 -0.224 -0.044 +0.126 -0.037 -0.058 False
NVDA    7  5                   cheap IV rank hedged  -1.15  71  -0.23  44  -0.64  115 -0.333 -0.091 +0.295 -0.039 -0.085 False
NVDA   30 10                             all hedged  -0.66  74  -0.65  47  -0.65  121 -0.248 -0.058 +0.173 -0.029 -0.066 False
NVDA    7  1               VIX backwardation hedged  -1.51  17  -0.31  36  -0.65   53 -0.180 -0.059 +0.127 -0.033 -0.061 False
NVDA   30  5     1-3 sessions after earnings    raw  -0.75   6  -0.26   2  -0.66    8 -0.246 -0.129 +0.232 -0.069 -0.095 False
NVDA    7  5                     VIX 5d jump    raw  -0.97  25  -0.49  17  -0.66   42 -0.522 -0.222 +0.462 -0.099 -0.165 False
NVDA   30  5                   cheap IV/RV20 hedged  -1.36  31  -0.14  22  -0.67   53 -0.182 -0.055 +0.128 -0.034 -0.054 False
NVDA    7 10 corr break, no earnings in hold hedged  -0.65   2  -0.65   3  -0.68    5 -0.430 -0.152 +0.103 -0.141 -0.174 False
NVDA    7  5                    cheap IV/HAR hedged  -1.32  18  -0.35  55  -0.71   73 -0.356 -0.116 +0.260 -0.054 -0.109 False
NVDA    7  5               corr break < -0.3 hedged  -1.03   9  -0.33   9  -0.73   18 -0.354 -0.149 +0.175 -0.112 -0.140 False
NVDA    7  5                   cheap IV/RV20 hedged  -1.14  32  -0.26  18  -0.76   50 -0.330 -0.110 +0.264 -0.054 -0.092 False
NVDA    7  5     1-3 sessions after earnings hedged  -0.62   6  -0.61   2  -0.76    8 -0.332 -0.135 +0.251 -0.082 -0.107 False
NVDA   30  5                    rich IV/RV20 hedged  -0.48  22  -1.01  24  -0.76   46 -0.245 -0.050 +0.094 -0.037 -0.069 False
NVDA   30  5                   cheap IV rank hedged  -1.90  55   0.19  24  -0.77   79 -0.174 -0.066 +0.122 -0.032 -0.057 False
NVDA    7  5                     rich IV/HAR hedged  -0.99  19  -0.24  22  -0.78   41 -0.331 -0.087 +0.255 -0.056 -0.100 False
NVDA    7 10                    rich IV/RV20 hedged  -0.75  11  -0.91   7  -0.78   18 -0.469 -0.165 +0.250 -0.113 -0.180 False
NVDA   30  1       cheap IV/HAR + |r| top20%    raw  -0.42  11  -1.15  46  -0.79   57 -0.091 -0.035 +0.083 -0.017 -0.026 False
NVDA   30  5               corr break < -0.3 hedged  -1.14   9  -0.35   9  -0.82   18 -0.206 -0.094 +0.110 -0.070 -0.085 False
NVDA    7  5 corr break, no earnings in hold hedged  -1.08   7  -0.33   9  -0.84   16 -0.352 -0.157 +0.190 -0.115 -0.141 False
NVDA    7  1                    cheap IV/HAR hedged  -2.26  90  -0.56 295  -0.85  385 -0.168 -0.066 +0.182 -0.021 -0.056 False
NVDA   30  5 corr break, no earnings in hold hedged  -1.30   7  -0.35   9  -0.86   16 -0.209 -0.094 +0.095 -0.074 -0.087 False
NVDA    7 10                             all hedged  -1.06  70  -0.50  47  -0.87  117 -0.383 -0.082 +0.250 -0.051 -0.102 False
NVDA    7  1                    cheap IV/HAR    raw  -2.26  90  -0.56 295  -0.87  385 -0.167 -0.066 +0.170 -0.021 -0.056 False
NVDA   30  5     1-3 sessions after earnings hedged  -1.11   6  -0.64   2  -0.91    8 -0.205 -0.096 +0.080 -0.069 -0.084 False
NVDA   30  5               VIX backwardation hedged  -0.75   1  -1.22   7  -0.91    8 -0.199 -0.068 +0.041 -0.076 -0.095 False
NVDA    7 10            earnings inside hold hedged  -0.75  10  -1.41   8  -0.93   18 -0.537 -0.189 +0.169 -0.145 -0.213 False
NVDA    7  5                             all hedged  -1.05 147  -0.96  97  -0.93  244 -0.353 -0.081 +0.281 -0.042 -0.088 False
NVDA    7  5               corr break < -0.3    raw  -1.36   9  -0.65   9  -0.94   18 -0.507 -0.293 +0.284 -0.193 -0.255 False
NVDA    7  5 corr break, no earnings in hold    raw  -1.36   7  -0.65   9  -0.94   16 -0.504 -0.306 +0.195 -0.208 -0.259 False
NVDA   30  1       cheap IV/HAR + |r| top20% hedged  -0.49  11  -1.36  46  -0.94   57 -0.097 -0.040 +0.060 -0.020 -0.031 False
NVDA   30  5                     VIX 5d jump hedged  -1.33  25  -1.03  17  -0.96   42 -0.223 -0.060 +0.105 -0.047 -0.071 False
NVDA    7  1                     VIX 5d jump    raw  -0.68 120  -1.47  87  -0.97  207 -0.183 -0.077 +0.152 -0.033 -0.071 False
NVDA   30  5               VIX backwardation    raw  -0.90   1  -1.46   7  -0.99    8 -0.259 -0.101 +0.072 -0.090 -0.105 False
NVDA    7  1                    rich IV/RV20    raw  -0.55 124  -1.94 116  -1.00  240 -0.173 -0.058 +0.108 -0.032 -0.067 False
NVDA   30 10 corr break, no earnings in hold    raw  -0.71   2  -1.27   3  -1.01    5 -0.386 -0.232 +0.002 -0.193 -0.223 False
NVDA    7 10 corr break, no earnings in hold    raw  -0.71   2  -1.29   3  -1.05    5 -0.628 -0.373 -0.020 -0.339 -0.393 False
NVDA   30  5                     VIX 5d jump    raw  -1.14  25  -0.98  17  -1.06   42 -0.248 -0.104 +0.158 -0.060 -0.095 False
NVDA   30  5 corr break, no earnings in hold    raw  -1.38   7  -0.62   9  -1.09   16 -0.234 -0.110 +0.072 -0.100 -0.122 False
NVDA    7  1                     VIX 5d jump hedged  -0.83 120  -1.52  87  -1.09  207 -0.186 -0.078 +0.129 -0.036 -0.072 False
NVDA   30  5               corr break < -0.3    raw  -1.46   9  -0.62   9  -1.09   18 -0.232 -0.111 +0.173 -0.092 -0.119 False
NVDA   30  5                             all hedged  -1.24 149  -1.04  97  -1.12  246 -0.183 -0.044 +0.124 -0.027 -0.052 False
NVDA   30  1                    rich IV/RV20    raw  -0.86 118  -1.87 121  -1.13  239 -0.077 -0.028 +0.033 -0.018 -0.033 False
NVDA    7  1                    rich IV/RV20 hedged  -0.67 124  -2.07 116  -1.14  240 -0.169 -0.057 +0.116 -0.035 -0.066 False
NVDA   30  1               VIX backwardation    raw  -1.43  17  -1.09  36  -1.17   53 -0.084 -0.027 +0.023 -0.023 -0.034 False
NVDA   30  1               VIX backwardation hedged  -1.58  17  -1.02  36  -1.17   53 -0.093 -0.040 +0.050 -0.026 -0.038 False
NVDA    7  1                   cheap IV rank    raw  -2.14 347  -0.40 297  -1.23  644 -0.183 -0.072 +0.162 -0.024 -0.061 False
NVDA    7  1                     rich IV/HAR    raw  -1.90  83  -0.70 104  -1.23  187 -0.167 -0.061 +0.129 -0.033 -0.059 False
NVDA    7  1                   cheap IV rank hedged  -2.19 347  -0.44 297  -1.27  644 -0.181 -0.073 +0.171 -0.025 -0.061 False
NVDA    7  1            shock day |r| top10%    raw  -1.59  64  -0.88  36  -1.32  100 -0.176 -0.084 +0.138 -0.047 -0.072 False
NVDA    7  1                     rich IV/HAR hedged  -1.87  83  -0.90 104  -1.34  187 -0.160 -0.068 +0.114 -0.036 -0.062 False
NVDA    7  1                   cheap IV/RV20    raw  -2.14 142  -0.44  99  -1.37  241 -0.192 -0.074 +0.162 -0.036 -0.066 False
NVDA    7  1            shock day |r| top10% hedged  -1.66  64  -1.00  36  -1.40  100 -0.179 -0.089 +0.122 -0.049 -0.072 False
NVDA    7  1                   cheap IV/RV20 hedged  -2.09 142  -0.60  99  -1.42  241 -0.193 -0.075 +0.173 -0.037 -0.067 False
NVDA   30  1     1-3 sessions after earnings    raw  -1.99  36  -0.87  24  -1.43   60 -0.099 -0.049 +0.018 -0.036 -0.049 False
NVDA   30  1     1-3 sessions after earnings hedged  -2.18  36  -0.73  24  -1.44   60 -0.100 -0.048 +0.020 -0.036 -0.050 False
NVDA   30  1                     VIX 5d jump    raw  -1.23 120  -2.28  87  -1.50  207 -0.096 -0.038 +0.043 -0.027 -0.043 False
NVDA   30  1                    rich IV/RV20 hedged  -1.16 118  -2.53 121  -1.53  239 -0.078 -0.029 +0.033 -0.022 -0.035 False
NVDA   30  1                     VIX 5d jump hedged  -1.47 120  -2.36  87  -1.72  207 -0.102 -0.041 +0.042 -0.029 -0.045 False
NVDA   30  1            shock day |r| top10%    raw  -2.02  64  -1.27  36  -1.72  100 -0.090 -0.041 +0.052 -0.026 -0.035 False
NVDA   30  1            shock day |r| top10% hedged  -2.08  64  -1.41  36  -1.80  100 -0.093 -0.042 +0.041 -0.029 -0.039 False
NVDA    7  1               corr break < -0.3    raw  -2.36  39  -1.31  50  -1.81   89 -0.194 -0.060 +0.110 -0.056 -0.072 False
NVDA    7  1 corr break, no earnings in hold    raw  -2.36  39  -1.31  50  -1.81   89 -0.194 -0.060 +0.110 -0.056 -0.072 False
NVDA    7  1 corr break, no earnings in hold hedged  -2.23  39  -1.60  50  -1.91   89 -0.192 -0.064 +0.111 -0.058 -0.073 False
NVDA    7  1               corr break < -0.3 hedged  -2.23  39  -1.60  50  -1.91   89 -0.192 -0.064 +0.111 -0.058 -0.073 False
NVDA   30  1                    cheap IV/HAR    raw  -1.10 103  -2.84 339  -1.92  442 -0.081 -0.033 +0.042 -0.020 -0.034 False
NVDA   30  1                     rich IV/HAR    raw  -2.60  90  -1.43 113  -1.92  203 -0.074 -0.026 +0.033 -0.020 -0.029 False
NVDA   30  1                    cheap IV/HAR hedged  -1.34 103  -2.80 339  -2.04  442 -0.082 -0.033 +0.038 -0.022 -0.035 False
NVDA    7  1                             all    raw  -2.59 746  -1.35 498  -2.05 1244 -0.182 -0.065 +0.162 -0.027 -0.060 False
NVDA    7  1                             all hedged  -2.73 746  -1.46 498  -2.16 1244 -0.181 -0.066 +0.160 -0.028 -0.060 False
NVDA   30  1                     rich IV/HAR hedged  -2.63  90  -1.86 113  -2.16  203 -0.073 -0.029 +0.031 -0.022 -0.031 False
NVDA   30  1               corr break < -0.3    raw  -2.80  39  -1.66  50  -2.39   89 -0.115 -0.049 +0.024 -0.048 -0.056 False
NVDA   30  1 corr break, no earnings in hold    raw  -2.80  39  -1.66  50  -2.39   89 -0.115 -0.049 +0.024 -0.048 -0.056 False
NVDA   30  1 corr break, no earnings in hold hedged  -2.78  39  -2.11  50  -2.53   89 -0.117 -0.046 +0.024 -0.050 -0.057 False
NVDA   30  1               corr break < -0.3 hedged  -2.78  39  -2.11  50  -2.53   89 -0.117 -0.046 +0.024 -0.050 -0.057 False
NVDA   30  1                   cheap IV/RV20 hedged  -3.64 152  -2.28 101  -3.14  253 -0.101 -0.041 +0.049 -0.034 -0.044 False
NVDA   30  1                   cheap IV/RV20    raw  -3.62 152  -2.30 101  -3.14  253 -0.104 -0.038 +0.044 -0.033 -0.043 False
NVDA   30  1                   cheap IV rank    raw  -5.59 277  -0.62 135  -3.28  412 -0.110 -0.040 +0.039 -0.035 -0.047 False
NVDA   30  1                   cheap IV rank hedged  -5.72 277  -0.71 135  -3.33  412 -0.107 -0.040 +0.037 -0.036 -0.048 False
NVDA   30  1                             all    raw  -5.99 746  -3.30 498  -4.91 1244 -0.093 -0.033 +0.046 -0.027 -0.038 False
NVDA   30  1                             all hedged  -6.54 746  -3.58 498  -5.30 1244 -0.093 -0.033 +0.043 -0.028 -0.039 False
```
