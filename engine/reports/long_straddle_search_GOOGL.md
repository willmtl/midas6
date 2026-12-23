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
GOOGL 15:50 NBBO, 1748 sessions; Sharpe annualized on h-session blocks (cash when off); pass (Sharpe >= 3 both halves): 0 of 168
   tk  dte  h                          signal    leg    sh1  n1    sh2  n2     sh    n    q10    q50    q90   mean   trim  pass
GOOGL   30 10            earnings inside hold hedged   0.26  12  -0.08  12   0.06   24 -0.288 -0.003 +0.318 +0.007 -0.023 False
GOOGL   30 10                     rich IV/HAR    raw    NaN   0  -0.01  31  -0.01   31 -0.346 -0.102 +0.475 -0.007 -0.064 False
GOOGL    7 10            earnings inside hold hedged   0.17  10  -0.27   9  -0.06   19 -0.419 -0.079 +0.402 -0.025 -0.071 False
GOOGL   30 10       cheap IV/HAR + |r| top20%    raw  -0.18   1  -0.58   1  -0.13    2 -0.365 -0.167 +0.351 -0.060 -0.140 False
GOOGL   30  5       cheap IV/HAR + |r| top20%    raw  -0.01   3  -0.74   3  -0.14    6 -0.207 -0.108 +0.455 -0.015 -0.064 False
GOOGL   30  5            earnings inside hold hedged  -0.33  12  -0.20  12  -0.17   24 -0.268 -0.062 +0.245 -0.024 -0.057 False
GOOGL    7  1            earnings inside hold    raw  -0.19  12  -0.16  12  -0.17   24 -0.433 -0.071 +0.459 -0.031 -0.091 False
GOOGL   30 10                    rich IV/RV20    raw  -0.46   8  -0.07  22  -0.19   30 -0.363 -0.084 +0.339 -0.022 -0.084 False
GOOGL    7 10     1-3 sessions after earnings hedged  -0.17   3  -0.41   1  -0.19    4 -0.398 -0.002 +0.319 -0.020 -0.069 False
GOOGL   30 10     1-3 sessions after earnings hedged  -0.53   3  -0.03   1  -0.20    4 -0.313 -0.018 +0.243 -0.021 -0.048 False
GOOGL    7  1            earnings inside hold hedged  -0.21  12  -0.20  12  -0.20   24 -0.436 -0.103 +0.388 -0.037 -0.103 False
GOOGL    7  5       cheap IV/HAR + |r| top20% hedged  -0.30   5   0.00   0  -0.21    5 -0.466 -0.150 +0.258 -0.113 -0.180 False
GOOGL   30 10                   cheap IV/RV20    raw  -0.59  14  -0.01  15  -0.23   29 -0.329 -0.182 +0.419 -0.043 -0.103 False
GOOGL    7 10                     rich IV/HAR hedged    NaN   0  -0.33  26  -0.23   26 -0.417 -0.088 +0.431 -0.045 -0.093 False
GOOGL    7 10               VIX backwardation hedged  -0.48   3  -0.21   5  -0.24    8 -0.406 -0.043 +0.262 -0.054 -0.087 False
GOOGL    7 10                     rich IV/HAR    raw    NaN   0  -0.35  26  -0.24   26 -0.596 -0.204 +0.682 -0.072 -0.158 False
GOOGL   30 10                     rich IV/HAR hedged    NaN   0  -0.37  31  -0.26   31 -0.253 -0.050 +0.285 -0.022 -0.052 False
GOOGL    7 10                    rich IV/RV20    raw  -0.24   9  -0.25  21  -0.26   30 -0.597 -0.136 +0.453 -0.061 -0.144 False
GOOGL    7  5               VIX backwardation hedged  -0.82   5  -0.10  12  -0.27   17 -0.453 -0.070 +0.266 -0.060 -0.107 False
GOOGL    7  5     1-3 sessions after earnings hedged  -0.04   7  -0.20   5  -0.28   12 -0.380 -0.070 +0.364 -0.029 -0.095 False
GOOGL    7  5            earnings inside hold hedged  -0.16  10  -0.13  12  -0.28   22 -0.453 -0.121 +0.404 -0.047 -0.107 False
GOOGL    7  5                     rich IV/HAR hedged    NaN   0  -0.41  61  -0.29   61 -0.403 -0.085 +0.393 -0.033 -0.089 False
GOOGL    7  5       cheap IV/HAR + |r| top20%    raw  -0.42   5  -0.58   0  -0.29    5 -0.558 -0.212 +0.568 -0.135 -0.239 False
GOOGL   30 10                    cheap IV/HAR    raw  -0.51  14  -0.18   6  -0.31   20 -0.345 -0.182 +0.384 -0.056 -0.113 False
GOOGL   30 10            earnings inside hold    raw  -0.61  12   0.10  12  -0.33   24 -0.404 -0.098 +0.387 -0.044 -0.095 False
GOOGL    7  5               VIX backwardation    raw  -0.65   5  -0.49  12  -0.35   17 -0.618 -0.213 +0.330 -0.146 -0.222 False
GOOGL    7  5     1-3 sessions after earnings    raw  -0.37   7  -0.26   5  -0.36   12 -0.411 -0.217 +0.536 -0.051 -0.142 False
GOOGL   30 10               VIX backwardation hedged  -0.62   4  -0.56   5  -0.38    9 -0.288 -0.050 +0.144 -0.069 -0.088 False
GOOGL   30  5     1-3 sessions after earnings hedged  -0.43   7  -0.63   6  -0.39   13 -0.211 -0.081 +0.184 -0.037 -0.061 False
GOOGL    7 10                    rich IV/RV20 hedged  -0.13   9  -0.65  21  -0.40   30 -0.409 -0.095 +0.316 -0.062 -0.111 False
GOOGL    7 10            earnings inside hold    raw  -0.89  10  -0.17   9  -0.41   19 -0.620 -0.171 +0.425 -0.122 -0.183 False
GOOGL   30 10       cheap IV/HAR + |r| top20% hedged  -0.58   1  -0.58   1  -0.41    2 -0.280 -0.045 +0.082 -0.077 -0.112 False
GOOGL    7 10       cheap IV/HAR + |r| top20%    raw  -0.58   3  -0.58   0  -0.41    3 -0.688 -0.424 +0.500 -0.261 -0.347 False
GOOGL   30  5     1-3 sessions after earnings    raw  -0.53   7  -0.11   6  -0.42   13 -0.231 -0.092 +0.163 -0.028 -0.074 False
GOOGL   30 10                   cheap IV/RV20 hedged  -0.72  14  -0.15  15  -0.43   29 -0.261 -0.040 +0.221 -0.029 -0.055 False
GOOGL    7 10       cheap IV/HAR + |r| top20% hedged  -0.61   3  -0.58   0  -0.43    3 -0.338 -0.157 +0.099 -0.125 -0.198 False
GOOGL   30  5            earnings inside hold    raw  -0.39  12  -0.37  12  -0.44   24 -0.335 -0.108 +0.384 -0.048 -0.081 False
GOOGL   30  1            earnings inside hold    raw  -0.59  12  -0.31  12  -0.44   24 -0.259 -0.091 +0.227 -0.047 -0.084 False
GOOGL    7 10                   cheap IV/RV20    raw  -0.31  12  -0.34  12  -0.44   24 -0.580 -0.267 +0.596 -0.097 -0.180 False
GOOGL    7  5                     rich IV/HAR    raw    NaN   0  -0.63  61  -0.45   61 -0.532 -0.174 +0.626 -0.062 -0.137 False
GOOGL   30 10                     VIX 5d jump hedged  -0.79  13  -0.36  12  -0.45   25 -0.227 -0.046 +0.201 -0.032 -0.056 False
GOOGL   30  1            earnings inside hold hedged  -0.62  12  -0.32  12  -0.45   24 -0.265 -0.086 +0.197 -0.049 -0.092 False
GOOGL    7 10     1-3 sessions after earnings    raw  -0.34   3  -0.91   1  -0.45    4 -0.599 -0.291 +0.469 -0.208 -0.267 False
GOOGL    7 10            shock day |r| top10% hedged  -0.48   8  -0.55   8  -0.46   16 -0.382 -0.127 +0.302 -0.069 -0.117 False
GOOGL   30 10                   cheap IV rank    raw  -1.19  28  -0.00  17  -0.47   45 -0.375 -0.211 +0.346 -0.085 -0.150 False
GOOGL   30  5                     VIX 5d jump    raw  -0.56  24  -1.42  25  -0.48   49 -0.240 -0.090 +0.248 -0.047 -0.080 False
GOOGL   30  5                     rich IV/HAR    raw    NaN   0  -0.70  62  -0.50   62 -0.240 -0.068 +0.197 -0.037 -0.069 False
GOOGL    7  5            earnings inside hold    raw  -0.53  10  -0.33  12  -0.51   22 -0.604 -0.203 +0.598 -0.115 -0.183 False
GOOGL   30  5       cheap IV/HAR + |r| top20% hedged  -0.67   3  -0.66   3  -0.51    6 -0.231 -0.088 +0.064 -0.054 -0.104 False
GOOGL   30 10            shock day |r| top10%    raw  -0.71   9  -0.62   8  -0.52   17 -0.405 -0.214 +0.364 -0.107 -0.157 False
GOOGL   30 10                    rich IV/RV20 hedged  -0.62   8  -0.49  22  -0.53   30 -0.245 -0.067 +0.167 -0.041 -0.071 False
GOOGL   30 10               VIX backwardation    raw  -0.58   4  -0.74   5  -0.56    9 -0.409 -0.244 +0.258 -0.147 -0.203 False
GOOGL    7 10                   cheap IV/RV20 hedged  -0.99  12  -0.18  12  -0.57   24 -0.363 -0.098 +0.274 -0.057 -0.106 False
GOOGL   30 10     1-3 sessions after earnings    raw  -0.14   3  -0.96   1  -0.57    4 -0.375 -0.203 +0.228 -0.127 -0.165 False
GOOGL    7  5                     VIX 5d jump    raw  -0.90  23  -0.58  25  -0.58   48 -0.528 -0.200 +0.477 -0.100 -0.164 False
GOOGL    7 10                     VIX 5d jump hedged  -0.84  11  -0.47  12  -0.58   23 -0.339 -0.074 +0.251 -0.052 -0.089 False
GOOGL   30 10            shock day |r| top10% hedged  -0.49   9  -0.85   8  -0.59   17 -0.295 -0.102 +0.217 -0.063 -0.088 False
GOOGL   30  5                    cheap IV/HAR    raw  -0.51  31  -0.85  13  -0.61   44 -0.209 -0.101 +0.174 -0.050 -0.080 False
GOOGL   30  5                    rich IV/RV20    raw  -0.67  19  -0.53  43  -0.61   62 -0.226 -0.064 +0.201 -0.035 -0.064 False
GOOGL    7  5            shock day |r| top10% hedged  -0.60  13  -0.64  16  -0.62   29 -0.414 -0.114 +0.276 -0.080 -0.125 False
GOOGL    7 10            shock day |r| top10%    raw  -0.89   8  -0.43   8  -0.62   16 -0.600 -0.310 +0.584 -0.164 -0.236 False
GOOGL   30  5                     rich IV/HAR hedged    NaN   0  -0.88  62  -0.62   62 -0.195 -0.053 +0.141 -0.033 -0.057 False
GOOGL   30  5                   cheap IV/RV20    raw  -1.02  28  -0.31  30  -0.63   58 -0.223 -0.101 +0.162 -0.048 -0.087 False
GOOGL   30  5               VIX backwardation    raw  -0.43   6  -0.86  12  -0.64   18 -0.290 -0.103 +0.208 -0.073 -0.107 False
GOOGL    7  5                    rich IV/RV20    raw  -0.73  22  -0.83  41  -0.65   63 -0.542 -0.144 +0.474 -0.099 -0.161 False
GOOGL    7 10               VIX backwardation    raw  -0.71   3  -0.79   5  -0.65    8 -0.634 -0.381 +0.288 -0.265 -0.338 False
GOOGL   30  5               VIX backwardation hedged  -0.97   6  -0.77  12  -0.67   18 -0.248 -0.053 +0.079 -0.070 -0.086 False
GOOGL    7  5                     VIX 5d jump hedged  -0.82  23  -0.83  25  -0.67   48 -0.368 -0.098 +0.271 -0.070 -0.114 False
GOOGL   30  5            shock day |r| top10% hedged  -0.83  14  -0.98  16  -0.69   30 -0.226 -0.083 +0.100 -0.055 -0.075 False
GOOGL    7  5                    cheap IV/HAR    raw  -0.88  37  -0.48  12  -0.70   49 -0.487 -0.212 +0.427 -0.117 -0.173 False
GOOGL   30 10                     VIX 5d jump    raw  -0.78  13  -0.94  12  -0.72   25 -0.368 -0.173 +0.294 -0.082 -0.137 False
GOOGL    7  5                    cheap IV/HAR hedged  -0.64  37  -0.96  12  -0.73   49 -0.374 -0.119 +0.222 -0.081 -0.127 False
GOOGL    7  5                   cheap IV/RV20    raw  -0.70  25  -0.67  28  -0.74   53 -0.525 -0.208 +0.472 -0.096 -0.175 False
GOOGL    7 10                    cheap IV/HAR    raw  -0.99  14  -0.35   5  -0.76   19 -0.626 -0.253 +0.435 -0.155 -0.218 False
GOOGL    7  5                   cheap IV/RV20 hedged  -1.08  25  -0.71  28  -0.78   53 -0.387 -0.143 +0.236 -0.088 -0.136 False
GOOGL    7 10                   cheap IV rank    raw  -1.28  24  -0.46  19  -0.78   43 -0.629 -0.326 +0.533 -0.150 -0.235 False
GOOGL   30 10                             all    raw  -1.39  73  -0.32  73  -0.80  146 -0.366 -0.148 +0.363 -0.059 -0.114 False
GOOGL   30 10 corr break, no earnings in hold    raw  -1.06   4  -0.72   8  -0.83   12 -0.366 -0.192 +0.165 -0.132 -0.176 False
GOOGL   30 10 corr break, no earnings in hold hedged  -0.84   4  -0.89   8  -0.84   12 -0.225 -0.066 +0.077 -0.066 -0.079 False
GOOGL    7 10 corr break, no earnings in hold hedged  -0.84   4  -0.88   8  -0.85   12 -0.360 -0.097 +0.111 -0.110 -0.132 False
GOOGL    7 10                    cheap IV/HAR hedged  -1.15  14  -0.96   5  -0.87   19 -0.403 -0.132 +0.152 -0.122 -0.160 False
GOOGL    7  5            shock day |r| top10%    raw  -0.93  13  -0.85  16  -0.87   29 -0.570 -0.202 +0.497 -0.113 -0.180 False
GOOGL   30 10                    cheap IV/HAR hedged  -1.10  14  -0.60   6  -0.87   20 -0.255 -0.092 +0.129 -0.071 -0.094 False
GOOGL    7  5                    rich IV/RV20 hedged  -0.66  22  -0.90  41  -0.89   63 -0.406 -0.090 +0.246 -0.083 -0.128 False
GOOGL   30  5                   cheap IV rank    raw  -1.85  52  -0.11  29  -0.90   81 -0.239 -0.123 +0.194 -0.061 -0.099 False
GOOGL   30  1       cheap IV/HAR + |r| top20% hedged  -1.08  20  -1.03   4  -0.91   24 -0.165 -0.060 +0.037 -0.055 -0.076 False
GOOGL   30  5                   cheap IV/RV20 hedged  -1.14  28  -0.58  30  -0.92   58 -0.211 -0.057 +0.115 -0.045 -0.068 False
GOOGL   30 10               corr break < -0.3    raw  -1.27   6  -0.84   9  -0.93   15 -0.366 -0.207 +0.151 -0.146 -0.186 False
GOOGL   30  5                    rich IV/RV20 hedged  -1.04  19  -0.85  43  -0.93   62 -0.208 -0.054 +0.102 -0.043 -0.066 False
GOOGL   30  1       cheap IV/HAR + |r| top20%    raw  -1.11  20  -1.05   4  -0.94   24 -0.162 -0.059 +0.028 -0.057 -0.078 False
GOOGL    7 10               corr break < -0.3 hedged  -0.96   6  -0.99   9  -0.97   15 -0.368 -0.126 +0.105 -0.122 -0.145 False
GOOGL   30  5            shock day |r| top10%    raw  -0.75  14  -0.90  16  -0.98   30 -0.265 -0.112 +0.140 -0.065 -0.095 False
GOOGL   30  5                     VIX 5d jump hedged  -1.10  24  -1.16  25  -0.99   49 -0.212 -0.057 +0.088 -0.053 -0.071 False
GOOGL    7 10 corr break, no earnings in hold    raw  -1.08   4  -0.84   8  -1.00   12 -0.620 -0.401 +0.228 -0.264 -0.328 False
GOOGL   30 10               corr break < -0.3 hedged  -0.97   6  -1.08   9  -1.01   15 -0.230 -0.074 +0.074 -0.076 -0.087 False
GOOGL    7 10               corr break < -0.3    raw  -1.22   6  -0.92   9  -1.02   15 -0.622 -0.413 +0.200 -0.277 -0.341 False
GOOGL    7  1                     rich IV/HAR    raw    NaN   0  -1.46 267  -1.03  267 -0.202 -0.070 +0.169 -0.034 -0.072 False
GOOGL   30  5                    cheap IV/HAR hedged  -1.02  31  -1.19  13  -1.08   44 -0.211 -0.067 +0.085 -0.059 -0.078 False
GOOGL    7 10                     VIX 5d jump    raw  -1.06  11  -1.34  12  -1.08   23 -0.629 -0.313 +0.394 -0.204 -0.273 False
GOOGL    7  5 corr break, no earnings in hold hedged  -1.02  12  -1.27  21  -1.10   33 -0.399 -0.129 +0.194 -0.123 -0.151 False
GOOGL    7 10                   cheap IV rank hedged  -1.40  24  -0.54  19  -1.12   43 -0.404 -0.133 +0.175 -0.113 -0.154 False
GOOGL    7  1               VIX backwardation hedged  -1.77  17  -0.94  58  -1.13   75 -0.235 -0.087 +0.222 -0.061 -0.087 False
GOOGL    7  1               VIX backwardation    raw  -1.69  17  -1.00  58  -1.15   75 -0.236 -0.094 +0.174 -0.062 -0.087 False
GOOGL    7 10                             all    raw  -1.94  69  -0.71  67  -1.16  136 -0.617 -0.265 +0.534 -0.132 -0.209 False
GOOGL   30 10                             all hedged  -1.57  73  -0.72  73  -1.17  146 -0.247 -0.058 +0.194 -0.042 -0.067 False
GOOGL    7  1     1-3 sessions after earnings    raw  -0.96  36  -1.58  36  -1.19   72 -0.206 -0.113 +0.173 -0.062 -0.089 False
GOOGL    7  1                     rich IV/HAR hedged    NaN   0  -1.69 267  -1.19  267 -0.195 -0.071 +0.168 -0.037 -0.072 False
GOOGL   30 10                   cheap IV rank hedged  -2.00  28  -0.19  17  -1.19   45 -0.270 -0.094 +0.131 -0.077 -0.103 False
GOOGL    7  1     1-3 sessions after earnings hedged  -0.88  36  -1.83  36  -1.22   72 -0.207 -0.102 +0.144 -0.061 -0.087 False
GOOGL    7  1       cheap IV/HAR + |r| top20%    raw  -1.57  22  -1.00   3  -1.26   25 -0.195 -0.124 +0.014 -0.095 -0.124 False
GOOGL    7 10                             all hedged  -1.42  69  -1.15  67  -1.27  136 -0.381 -0.105 +0.264 -0.076 -0.118 False
GOOGL    7  5               corr break < -0.3 hedged  -1.16  14  -1.40  22  -1.28   36 -0.417 -0.136 +0.185 -0.135 -0.162 False
GOOGL    7  5                   cheap IV rank    raw  -1.64  62  -0.54  54  -1.30  116 -0.535 -0.250 +0.541 -0.114 -0.186 False
GOOGL   30  5 corr break, no earnings in hold hedged  -1.21  13  -1.60  21  -1.31   34 -0.191 -0.070 +0.051 -0.067 -0.078 False
GOOGL    7  1       cheap IV/HAR + |r| top20% hedged  -1.68  22  -0.99   3  -1.32   25 -0.188 -0.114 +0.016 -0.095 -0.121 False
GOOGL    7  5 corr break, no earnings in hold    raw  -1.79  12  -1.34  21  -1.46   33 -0.528 -0.319 +0.155 -0.237 -0.282 False
GOOGL   30  5               corr break < -0.3 hedged  -1.31  15  -1.65  22  -1.49   37 -0.211 -0.074 +0.050 -0.074 -0.084 False
GOOGL    7  5                             all    raw  -1.94 144  -1.35 145  -1.53  289 -0.535 -0.211 +0.524 -0.100 -0.166 False
GOOGL   30  5 corr break, no earnings in hold    raw  -1.83  13  -1.64  21  -1.58   34 -0.219 -0.114 +0.035 -0.099 -0.117 False
GOOGL    7  5               corr break < -0.3    raw  -1.95  14  -1.46  22  -1.58   36 -0.566 -0.350 +0.142 -0.253 -0.297 False
GOOGL    7  1                    cheap IV/HAR    raw  -2.46 185  -0.55  73  -1.59  258 -0.180 -0.086 +0.148 -0.040 -0.067 False
GOOGL    7  1                    cheap IV/HAR hedged  -2.62 185  -0.44  73  -1.60  258 -0.178 -0.081 +0.132 -0.040 -0.067 False
GOOGL   30  5                   cheap IV rank hedged  -2.69  52  -0.42  29  -1.65   81 -0.212 -0.079 +0.097 -0.064 -0.083 False
GOOGL    7  5                   cheap IV rank hedged  -1.74  62  -1.59  54  -1.66  116 -0.400 -0.129 +0.237 -0.095 -0.137 False
GOOGL   30  5               corr break < -0.3    raw  -1.87  15  -1.75  22  -1.67   37 -0.247 -0.119 +0.031 -0.109 -0.126 False
GOOGL    7  1                    rich IV/RV20    raw  -2.17 121  -1.48 175  -1.76  296 -0.203 -0.050 +0.089 -0.043 -0.070 False
GOOGL    7  5                             all hedged  -1.95 144  -1.80 145  -1.82  289 -0.392 -0.107 +0.280 -0.074 -0.116 False
GOOGL   30  5                             all    raw  -2.65 147  -1.42 148  -1.85  295 -0.233 -0.096 +0.195 -0.052 -0.083 False
GOOGL    7  1                    rich IV/RV20 hedged  -2.26 121  -1.77 175  -1.97  296 -0.198 -0.054 +0.098 -0.047 -0.072 False
GOOGL   30  1               VIX backwardation    raw  -1.67  17  -2.41  58  -2.03   75 -0.177 -0.063 +0.034 -0.070 -0.080 False
GOOGL   30  1               VIX backwardation hedged  -1.76  17  -2.41  58  -2.06   75 -0.182 -0.063 +0.027 -0.071 -0.082 False
GOOGL    7  1            shock day |r| top10%    raw  -2.31  66  -1.85  66  -2.07  132 -0.241 -0.131 +0.090 -0.092 -0.124 False
GOOGL    7  1            shock day |r| top10% hedged  -2.33  66  -1.94  66  -2.13  132 -0.242 -0.127 +0.132 -0.091 -0.122 False
GOOGL    7  1                   cheap IV/RV20    raw  -3.26 137  -1.57 163  -2.19  300 -0.222 -0.099 +0.138 -0.060 -0.091 False
GOOGL    7  1 corr break, no earnings in hold hedged  -2.49  73  -2.03 104  -2.23  177 -0.198 -0.103 +0.128 -0.067 -0.090 False
GOOGL    7  1 corr break, no earnings in hold    raw  -2.49  73  -2.13 104  -2.28  177 -0.204 -0.106 +0.138 -0.069 -0.093 False
GOOGL    7  1               corr break < -0.3 hedged  -2.60  75  -2.12 105  -2.33  180 -0.204 -0.104 +0.127 -0.071 -0.094 False
GOOGL    7  1               corr break < -0.3    raw  -2.58  75  -2.21 105  -2.36  180 -0.211 -0.107 +0.135 -0.072 -0.096 False
GOOGL   30  1     1-3 sessions after earnings hedged  -2.28  36  -2.76  36  -2.42   72 -0.140 -0.073 +0.011 -0.064 -0.074 False
GOOGL   30  1     1-3 sessions after earnings    raw  -2.35  36  -2.68  36  -2.44   72 -0.144 -0.074 +0.013 -0.065 -0.075 False
GOOGL    7  1                   cheap IV/RV20 hedged  -3.48 137  -1.85 163  -2.47  300 -0.218 -0.095 +0.128 -0.064 -0.092 False
GOOGL    7  1                     VIX 5d jump    raw  -3.57 123  -1.85 140  -2.57  263 -0.240 -0.108 +0.161 -0.071 -0.099 False
GOOGL   30  5                             all hedged  -3.19 147  -2.05 148  -2.58  295 -0.202 -0.060 +0.104 -0.050 -0.069 False
GOOGL    7  1                     VIX 5d jump hedged  -3.65 123  -1.91 140  -2.66  263 -0.239 -0.111 +0.160 -0.072 -0.099 False
GOOGL   30  1            shock day |r| top10%    raw  -3.07  66  -2.93  66  -3.00  132 -0.155 -0.076 +0.006 -0.072 -0.085 False
GOOGL   30  1            shock day |r| top10% hedged  -3.03  66  -3.14  66  -3.07  132 -0.148 -0.077 +0.005 -0.072 -0.084 False
GOOGL   30  1                     rich IV/HAR    raw    NaN   0  -4.46 277  -3.09  277 -0.106 -0.041 +0.023 -0.042 -0.053 False
GOOGL   30  1                     rich IV/HAR hedged    NaN   0  -4.56 277  -3.16  277 -0.108 -0.043 +0.021 -0.042 -0.053 False
GOOGL   30  1                    cheap IV/HAR    raw  -3.43 165  -3.52  67  -3.29  232 -0.106 -0.046 +0.032 -0.044 -0.054 False
GOOGL   30  1                    cheap IV/HAR hedged  -3.52 165  -3.50  67  -3.35  232 -0.104 -0.047 +0.032 -0.045 -0.054 False
GOOGL    7  1                   cheap IV rank    raw  -4.55 408  -2.62 432  -3.50  840 -0.210 -0.102 +0.144 -0.057 -0.088 False
GOOGL   30  1                    rich IV/RV20    raw  -3.10  96  -3.91 212  -3.52  308 -0.119 -0.040 +0.021 -0.044 -0.055 False
GOOGL   30  1                    rich IV/RV20 hedged  -3.02  96  -4.11 212  -3.60  308 -0.119 -0.041 +0.021 -0.046 -0.057 False
GOOGL    7  1                   cheap IV rank hedged  -4.66 408  -2.84 432  -3.69  840 -0.207 -0.099 +0.139 -0.058 -0.088 False
GOOGL   30  1 corr break, no earnings in hold hedged  -3.40  72  -4.24 104  -3.83  176 -0.119 -0.057 +0.000 -0.059 -0.067 False
GOOGL   30  1               corr break < -0.3 hedged  -3.49  74  -4.24 105  -3.87  179 -0.126 -0.058 -0.001 -0.061 -0.069 False
GOOGL   30  1 corr break, no earnings in hold    raw  -3.45  72  -4.33 104  -3.90  176 -0.120 -0.055 -0.001 -0.059 -0.066 False
GOOGL   30  1               corr break < -0.3    raw  -3.51  74  -4.33 105  -3.93  179 -0.123 -0.056 -0.003 -0.060 -0.068 False
GOOGL   30  1                     VIX 5d jump    raw  -4.81 123  -3.61 140  -4.11  263 -0.154 -0.064 +0.030 -0.065 -0.076 False
GOOGL   30  1                     VIX 5d jump hedged  -4.79 123  -3.65 140  -4.15  263 -0.156 -0.066 +0.026 -0.066 -0.077 False
GOOGL   30  1                   cheap IV/RV20    raw  -3.81 143  -4.79 158  -4.29  301 -0.124 -0.058 +0.017 -0.053 -0.064 False
GOOGL   30  1                   cheap IV/RV20 hedged  -3.86 143  -4.82 158  -4.32  301 -0.127 -0.056 +0.022 -0.052 -0.063 False
GOOGL    7  1                             all    raw  -5.53 747  -3.96 745  -4.70 1492 -0.215 -0.090 +0.144 -0.055 -0.085 False
GOOGL    7  1                             all hedged  -5.73 747  -4.31 745  -4.99 1492 -0.210 -0.088 +0.138 -0.056 -0.085 False
GOOGL   30  1                   cheap IV rank    raw  -6.91 259  -3.29 144  -5.25  403 -0.134 -0.059 +0.021 -0.056 -0.067 False
GOOGL   30  1                   cheap IV rank hedged  -6.95 259  -3.61 144  -5.43  403 -0.138 -0.057 +0.014 -0.057 -0.067 False
GOOGL   30  1                             all    raw -12.84 746  -9.63 745 -11.14 1491 -0.131 -0.056 +0.022 -0.055 -0.065 False
GOOGL   30  1                             all hedged -12.88 746 -10.03 745 -11.40 1491 -0.130 -0.055 +0.019 -0.055 -0.065 False
```
