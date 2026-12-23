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
  macro    FOMC decision inside the hold / next session; term: 7 DTE IV / 30 DTE IV bottom 20% (front cheap), and with FOMC
  events   single names: earnings reaction inside the hold; 1..3 sessions after a reaction; corr break without earnings
Book: non-overlapping blocks of h sessions; a block holds one straddle when its signal is on at the block start, else
cash. Sharpe = mean / sd of block returns * sqrt(252 / h), median over the h block offsets; premium sizing cancels out.
Halves 2021..2023 | 2024+; pass = Sharpe >= 3 in both halves. Tails per trade (q10 / q50 / q90, mean without the top 5%).
  cd backend && deck-stack exec backend -- env PYTHONPATH=/app CHAIN_DIR=/app/engine/.cache/chain_src TK=QQQ timeout 3h python -m engine.experiments.long_straddle_search
```
QQQ 15:50 NBBO, 1751 sessions; Sharpe annualized on h-session blocks (cash when off); pass (Sharpe >= 3 both halves): 0 of 180
 tk  dte  h                         signal    leg    sh1  n1    sh2  n2     sh    n    q10    q50    q90   mean   trim  pass
QQQ    7  5           FOMC 1 session ahead    raw   0.17   6  -0.13   6   0.02   12 -0.605 -0.113 +0.954 +0.003 -0.092 False
QQQ    7  5 front cheap + FOMC inside hold hedged  -0.09   2   0.58   0  -0.06    2 -0.194 +0.049 +0.245 +0.029 -0.031 False
QQQ    7  5                    rich IV/HAR hedged  -0.82   5   0.04  29  -0.09   34 -0.368 -0.090 +0.503 -0.017 -0.089 False
QQQ   30  5 front cheap + FOMC inside hold hedged  -0.16   2  -0.58   0  -0.12    2 -0.074 -0.039 +0.101 -0.002 -0.025 False
QQQ   30  5           FOMC 1 session ahead    raw  -0.47   7  -0.36   6  -0.14   13 -0.228 -0.074 +0.276 -0.018 -0.049 False
QQQ   30 10                  cheap IV/RV20    raw  -0.12  11  -0.27  18  -0.15   29 -0.364 -0.130 +0.437 -0.025 -0.081 False
QQQ    7  5                    rich IV/HAR    raw   0.35   5  -0.20  29  -0.15   34 -0.592 -0.186 +0.866 -0.008 -0.098 False
QQQ   30  5              VIX backwardation hedged  -1.09   5   0.03  12  -0.16   17 -0.226 -0.067 +0.227 -0.020 -0.067 False
QQQ    7 10                    rich IV/HAR hedged  -0.63   2  -0.20  20  -0.20   22 -0.343 -0.085 +0.314 -0.056 -0.109 False
QQQ    7  5              VIX backwardation hedged  -0.93   5   0.01  12  -0.20   17 -0.366 -0.081 +0.475 -0.039 -0.114 False
QQQ    7 10                    rich IV/HAR    raw  -0.33   2  -0.32  20  -0.20   22 -0.556 -0.178 +0.693 -0.044 -0.130 False
QQQ    7 10                  cheap IV/RV20    raw  -0.32  10  -0.27  17  -0.24   27 -0.632 -0.246 +0.743 -0.057 -0.141 False
QQQ    7  5           FOMC 1 session ahead hedged  -0.58   6   0.05   6  -0.24   12 -0.334 -0.081 +0.232 -0.078 -0.122 False
QQQ    7 10           FOMC 1 session ahead    raw  -0.64   1  -0.44   3  -0.28    4 -0.576 -0.339 +0.546 -0.146 -0.233 False
QQQ   30 10           FOMC 1 session ahead    raw  -0.58   1  -0.53   3  -0.30    4 -0.338 -0.176 +0.320 -0.065 -0.124 False
QQQ   30  5           FOMC 1 session ahead hedged  -0.58   7  -0.02   6  -0.32   13 -0.193 -0.050 +0.095 -0.045 -0.060 False
QQQ    7  5                    VIX 5d jump hedged  -1.19  23  -0.26  25  -0.37   48 -0.368 -0.098 +0.316 -0.056 -0.111 False
QQQ   30  5                    rich IV/HAR hedged  -0.86   4  -0.40  35  -0.38   39 -0.171 -0.050 +0.118 -0.026 -0.052 False
QQQ    7  5               FOMC inside hold    raw  -0.52  22  -0.45  24  -0.38   46 -0.591 -0.225 +0.680 -0.084 -0.151 False
QQQ   30 10                    rich IV/HAR hedged  -0.72   1  -0.46  22  -0.39   23 -0.236 -0.067 +0.180 -0.049 -0.080 False
QQQ    7  5      cheap IV/HAR + |r| top20%    raw  -0.58   1  -0.50   4  -0.40    5 -0.604 -0.134 +0.283 -0.167 -0.230 False
QQQ   30 10              VIX backwardation hedged  -0.58   4  -0.49   6  -0.41   10 -0.229 -0.081 +0.164 -0.026 -0.079 False
QQQ    7 10      cheap IV/HAR + |r| top20%    raw  -0.58   0  -0.58   1  -0.41    1 -0.653 -0.263 +0.445 -0.208 -0.290 False
QQQ   30 10      cheap IV/HAR + |r| top20% hedged  -0.58   0  -0.58   1  -0.41    1 -0.231 -0.095 +0.134 -0.079 -0.108 False
QQQ    7 10              VIX backwardation    raw  -0.58   3  -0.34   6  -0.42    9 -0.608 -0.349 +0.527 -0.175 -0.243 False
QQQ    7  5 front cheap + FOMC inside hold    raw  -0.58   2  -0.58   0  -0.43    2 -0.502 -0.359 +0.072 -0.230 -0.302 False
QQQ    7 10           shock day |r| top10% hedged  -0.80   4  -0.58   3  -0.44    7 -0.355 -0.107 +0.248 -0.060 -0.108 False
QQQ    7 10              VIX backwardation hedged  -0.58   3  -0.52   6  -0.44    9 -0.333 -0.110 +0.200 -0.085 -0.138 False
QQQ   30  5 front cheap + FOMC inside hold    raw  -0.63   2  -0.58   0  -0.45    2 -0.132 -0.057 +0.001 -0.068 -0.086 False
QQQ   30 10              VIX backwardation    raw  -0.63   4  -0.36   6  -0.45   10 -0.354 -0.211 +0.358 -0.113 -0.156 False
QQQ   30 10                  cheap IV/RV20 hedged  -0.95  11  -0.23  18  -0.46   29 -0.232 -0.067 +0.144 -0.050 -0.086 False
QQQ    7 10                   cheap IV/HAR    raw   0.22   7  -1.08  10  -0.47   17 -0.616 -0.311 +0.534 -0.127 -0.198 False
QQQ   30 10           shock day |r| top10% hedged  -0.90   5  -0.51   3  -0.48    8 -0.232 -0.077 +0.174 -0.037 -0.076 False
QQQ   30 10      cheap IV/HAR + |r| top20%    raw  -0.58   0  -0.65   1  -0.48    1 -0.362 -0.218 +0.182 -0.145 -0.189 False
QQQ   30 10               FOMC inside hold    raw  -0.25  24  -0.87  24  -0.51   48 -0.350 -0.141 +0.341 -0.058 -0.104 False
QQQ   30 10           FOMC 1 session ahead hedged  -0.63   1   0.03   3  -0.51    4 -0.220 -0.065 +0.092 -0.062 -0.083 False
QQQ    7 10               FOMC inside hold    raw  -0.44  21  -0.82  24  -0.52   45 -0.596 -0.223 +0.578 -0.101 -0.169 False
QQQ    7 10           shock day |r| top10%    raw  -0.86   4  -0.41   3  -0.53    7 -0.657 -0.366 +0.496 -0.242 -0.307 False
QQQ    7 10      cheap IV/HAR + |r| top20% hedged  -0.58   0  -0.64   1  -0.53    1 -0.387 -0.215 +0.171 -0.153 -0.200 False
QQQ   30  5      cheap IV/HAR + |r| top20%    raw  -0.58   1  -0.60   6  -0.53    7 -0.190 -0.067 +0.092 -0.065 -0.080 False
QQQ   30 10                    rich IV/HAR    raw  -0.12   1  -0.64  22  -0.55   23 -0.347 -0.146 +0.299 -0.079 -0.125 False
QQQ    7  5           shock day |r| top10%    raw  -1.43  13   0.05  10  -0.56   23 -0.588 -0.268 +0.476 -0.151 -0.214 False
QQQ   30  5      cheap IV/HAR + |r| top20% hedged  -0.58   1  -0.62   6  -0.56    7 -0.190 -0.063 +0.085 -0.062 -0.075 False
QQQ    7 10                  cheap IV/RV20 hedged  -0.89  10  -0.66  17  -0.56   27 -0.389 -0.099 +0.202 -0.093 -0.141 False
QQQ    7 10                   cheap IV/HAR hedged  -0.59   7  -0.56  10  -0.56   17 -0.333 -0.138 +0.238 -0.081 -0.119 False
QQQ   30  5                    rich IV/HAR    raw   0.17   4  -0.86  35  -0.57   39 -0.208 -0.076 +0.203 -0.036 -0.062 False
QQQ    7 10 front cheap + FOMC inside hold hedged  -0.64   4  -0.64   0  -0.57    4 -0.411 -0.186 +0.072 -0.166 -0.201 False
QQQ    7  5               FOMC inside hold hedged  -0.70  22  -0.60  24  -0.58   46 -0.407 -0.102 +0.285 -0.071 -0.115 False
QQQ    7 10           FOMC 1 session ahead hedged  -0.65   1  -0.51   3  -0.59    4 -0.448 -0.111 +0.145 -0.123 -0.162 False
QQQ   30 10 front cheap + FOMC inside hold hedged  -0.70   4  -0.71   0  -0.59    4 -0.274 -0.121 +0.092 -0.106 -0.130 False
QQQ   30  5               FOMC inside hold    raw  -0.71  24  -0.57  24  -0.59   48 -0.221 -0.090 +0.237 -0.038 -0.062 False
QQQ    7  5      cheap IV/HAR + |r| top20% hedged  -0.58   1  -0.81   4  -0.61    5 -0.452 -0.179 +0.096 -0.170 -0.203 False
QQQ   30 10           shock day |r| top10%    raw  -0.79   5  -0.53   3  -0.62    8 -0.390 -0.244 +0.265 -0.136 -0.180 False
QQQ   30 10                   cheap IV/HAR    raw  -0.05   4  -1.01  11  -0.64   15 -0.345 -0.168 +0.293 -0.096 -0.130 False
QQQ    7  5              VIX backwardation    raw  -0.98   5  -0.06  12  -0.64   17 -0.612 -0.187 +0.404 -0.100 -0.165 False
QQQ    7 10 front cheap + FOMC inside hold    raw  -0.58   4  -0.78   0  -0.66    4 -0.562 -0.361 +0.123 -0.264 -0.319 False
QQQ    7 10                   rich IV/RV20    raw  -1.10  11  -0.51  19  -0.68   30 -0.618 -0.266 +0.380 -0.164 -0.234 False
QQQ   30  5                  cheap IV/RV20    raw  -0.98  21  -0.70  35  -0.68   56 -0.217 -0.091 +0.207 -0.039 -0.072 False
QQQ   30 10                    VIX 5d jump hedged  -1.44  10  -0.29  12  -0.70   22 -0.229 -0.087 +0.161 -0.047 -0.084 False
QQQ    7  5                   cheap IV/HAR    raw  -0.52  14  -0.85  24  -0.70   38 -0.593 -0.263 +0.624 -0.113 -0.181 False
QQQ    7  5                  cheap IV/RV20    raw  -0.66  25  -0.54  34  -0.71   59 -0.601 -0.228 +0.633 -0.092 -0.163 False
QQQ   30 10 front cheap + FOMC inside hold    raw  -0.80   4  -0.81   0  -0.72    4 -0.383 -0.225 +0.068 -0.173 -0.200 False
QQQ   30  5                    VIX 5d jump hedged  -1.88  23  -0.36  25  -0.72   48 -0.192 -0.074 +0.112 -0.048 -0.076 False
QQQ    7  1              VIX backwardation    raw  -1.82  17  -0.32  58  -0.73   75 -0.243 -0.081 +0.247 -0.043 -0.077 False
QQQ    7  5           shock day |r| top10% hedged  -1.37  13   0.12  10  -0.73   23 -0.382 -0.173 +0.282 -0.078 -0.142 False
QQQ    7 10                    VIX 5d jump hedged  -1.17  10  -0.35  12  -0.73   22 -0.338 -0.112 +0.227 -0.078 -0.121 False
QQQ    7  1              VIX backwardation hedged  -1.86  17  -0.36  58  -0.76   75 -0.247 -0.088 +0.226 -0.045 -0.079 False
QQQ   30  5              VIX backwardation    raw  -1.10   5  -0.69  12  -0.77   17 -0.245 -0.093 +0.142 -0.065 -0.090 False
QQQ   30 10                   cheap IV/HAR hedged  -0.73   4  -0.80  11  -0.77   15 -0.232 -0.084 +0.128 -0.061 -0.085 False
QQQ    7 10                    VIX 5d jump    raw  -1.27  10  -0.50  12  -0.82   22 -0.614 -0.272 +0.384 -0.163 -0.221 False
QQQ    7  5                    VIX 5d jump    raw  -1.11  23  -0.63  25  -0.83   48 -0.601 -0.289 +0.467 -0.143 -0.213 False
QQQ   30 10               FOMC inside hold hedged  -1.07  24  -0.38  24  -0.84   48 -0.222 -0.064 +0.161 -0.046 -0.067 False
QQQ   30 10                    VIX 5d jump    raw  -1.12  10  -0.62  12  -0.85   22 -0.363 -0.178 +0.221 -0.112 -0.148 False
QQQ   30  5                   cheap IV/HAR    raw  -0.27  11  -1.62  23  -0.86   34 -0.193 -0.076 +0.146 -0.050 -0.070 False
QQQ    7  5                   rich IV/RV20 hedged  -1.02  21  -0.65  30  -0.86   51 -0.410 -0.145 +0.255 -0.099 -0.144 False
QQQ   30 10 front cheap IV7/IV30 bottom20%    raw  -0.72  16  -1.21  16  -0.88   32 -0.362 -0.196 +0.249 -0.112 -0.154 False
QQQ   30  5                  cheap IV/RV20 hedged  -1.62  21  -0.36  35  -0.88   56 -0.185 -0.055 +0.092 -0.044 -0.064 False
QQQ   30  1              VIX backwardation    raw  -1.98  17  -0.50  58  -0.95   75 -0.105 -0.043 +0.066 -0.025 -0.038 False
QQQ    7 10               FOMC inside hold hedged  -1.14  21  -0.62  24  -0.95   45 -0.362 -0.098 +0.251 -0.080 -0.112 False
QQQ   30 10                   rich IV/RV20    raw  -1.19  10  -0.61  18  -0.96   28 -0.359 -0.178 +0.196 -0.116 -0.156 False
QQQ   30  1              VIX backwardation hedged  -2.04  17  -0.54  58  -0.98   75 -0.101 -0.043 +0.053 -0.026 -0.041 False
QQQ    7 10 front cheap IV7/IV30 bottom20%    raw  -0.77  15  -1.29  16  -0.98   31 -0.621 -0.350 +0.436 -0.198 -0.261 False
QQQ   30  5           shock day |r| top10%    raw  -1.43  13  -0.26  10  -0.98   23 -0.232 -0.113 +0.138 -0.076 -0.102 False
QQQ   30 10                  cheap IV rank    raw  -0.93  37  -1.39  30  -0.99   67 -0.361 -0.178 +0.312 -0.091 -0.134 False
QQQ   30  5           shock day |r| top10% hedged  -1.53  13  -0.49  10  -1.00   23 -0.184 -0.084 +0.100 -0.051 -0.086 False
QQQ   30  5                   cheap IV/HAR hedged  -0.80  11  -1.13  23  -1.00   34 -0.175 -0.059 +0.099 -0.047 -0.059 False
QQQ    7 10                   rich IV/RV20 hedged  -1.13  11  -1.04  19  -1.02   30 -0.404 -0.114 +0.190 -0.116 -0.141 False
QQQ   30  1      cheap IV/HAR + |r| top20%    raw  -0.97   3  -1.32  27  -1.04   30 -0.128 -0.052 +0.049 -0.042 -0.056 False
QQQ   30  1      cheap IV/HAR + |r| top20% hedged  -0.97   3  -1.34  27  -1.05   30 -0.128 -0.051 +0.033 -0.044 -0.058 False
QQQ    7  5                   cheap IV/HAR hedged  -0.88  14  -1.17  24  -1.06   38 -0.463 -0.169 +0.241 -0.116 -0.157 False
QQQ    7  5                   rich IV/RV20    raw  -1.35  21  -0.93  30  -1.09   51 -0.605 -0.303 +0.410 -0.157 -0.225 False
QQQ   30  5               FOMC inside hold hedged  -1.43  24  -0.67  24  -1.11   48 -0.172 -0.057 +0.108 -0.041 -0.058 False
QQQ   30 10                            all    raw  -1.33  73  -1.06  74  -1.11  147 -0.357 -0.165 +0.335 -0.073 -0.120 False
QQQ    7  1               FOMC inside hold hedged  -1.34  24  -0.91  24  -1.13   48 -0.269 -0.116 +0.076 -0.086 -0.126 False
QQQ    7  1           FOMC 1 session ahead hedged  -1.34  24  -0.91  24  -1.13   48 -0.269 -0.116 +0.076 -0.086 -0.126 False
QQQ    7  1               FOMC inside hold    raw  -1.32  24  -0.98  24  -1.16   48 -0.271 -0.120 +0.087 -0.086 -0.125 False
QQQ    7  1           FOMC 1 session ahead    raw  -1.32  24  -0.98  24  -1.16   48 -0.271 -0.120 +0.087 -0.086 -0.125 False
QQQ    7  5                  cheap IV/RV20 hedged  -1.40  25  -0.99  34  -1.16   59 -0.433 -0.112 +0.241 -0.107 -0.145 False
QQQ    7 10 front cheap IV7/IV30 bottom20% hedged  -1.24  15  -1.18  16  -1.16   31 -0.427 -0.153 +0.228 -0.135 -0.167 False
QQQ    7 10                            all    raw  -1.46  68  -1.07  74  -1.19  142 -0.610 -0.268 +0.551 -0.125 -0.197 False
QQQ   30  1           FOMC 1 session ahead    raw  -1.42  24  -1.08  24  -1.25   48 -0.116 -0.047 +0.064 -0.038 -0.050 False
QQQ   30  1               FOMC inside hold    raw  -1.42  24  -1.08  24  -1.25   48 -0.116 -0.047 +0.064 -0.038 -0.050 False
QQQ   30 10 front cheap IV7/IV30 bottom20% hedged  -1.10  16  -1.15  16  -1.27   32 -0.278 -0.110 +0.128 -0.089 -0.109 False
QQQ   30 10                   rich IV/RV20 hedged  -1.24  10  -1.27  18  -1.27   28 -0.267 -0.101 +0.102 -0.095 -0.113 False
QQQ   30  5                    VIX 5d jump    raw  -1.88  23  -0.82  25  -1.28   48 -0.241 -0.108 +0.103 -0.079 -0.107 False
QQQ    7 10                  cheap IV rank    raw  -0.80  37  -1.50  31  -1.29   68 -0.597 -0.316 +0.535 -0.159 -0.227 False
QQQ   30  1           FOMC 1 session ahead hedged  -1.51  24  -1.04  24  -1.29   48 -0.119 -0.051 +0.051 -0.039 -0.052 False
QQQ   30  1               FOMC inside hold hedged  -1.51  24  -1.04  24  -1.29   48 -0.119 -0.051 +0.051 -0.039 -0.052 False
QQQ    7  5 front cheap IV7/IV30 bottom20%    raw  -1.67  36  -1.27  33  -1.30   69 -0.619 -0.343 +0.460 -0.193 -0.261 False
QQQ    7  1      cheap IV/HAR + |r| top20%    raw  -1.13   4  -1.66  25  -1.38   29 -0.221 -0.125 +0.030 -0.097 -0.121 False
QQQ    7  1      cheap IV/HAR + |r| top20% hedged  -1.13   4  -1.68  25  -1.39   29 -0.220 -0.136 +0.027 -0.099 -0.123 False
QQQ    7  5                  cheap IV rank    raw  -1.58  71  -1.31  58  -1.49  129 -0.606 -0.315 +0.558 -0.161 -0.229 False
QQQ    7  1                    rich IV/HAR    raw  -1.48  20  -1.84 147  -1.54  167 -0.189 -0.092 +0.112 -0.051 -0.081 False
QQQ    7  1                    rich IV/HAR hedged  -1.52  20  -1.88 147  -1.57  167 -0.194 -0.089 +0.109 -0.052 -0.082 False
QQQ    7  5                            all    raw  -2.09 144  -1.31 147  -1.60  291 -0.601 -0.269 +0.601 -0.115 -0.185 False
QQQ    7  5 front cheap IV7/IV30 bottom20% hedged  -1.77  36  -1.63  33  -1.62   69 -0.499 -0.191 +0.209 -0.157 -0.204 False
QQQ   30 10                            all hedged  -3.10  73  -0.89  74  -1.68  147 -0.240 -0.079 +0.135 -0.064 -0.088 False
QQQ   30  5 front cheap IV7/IV30 bottom20%    raw  -2.00  37  -1.73  33  -1.69   70 -0.215 -0.116 +0.093 -0.084 -0.105 False
QQQ   30  5                   rich IV/RV20    raw  -2.17  22  -1.28  36  -1.72   58 -0.237 -0.109 +0.058 -0.090 -0.110 False
QQQ    7 10                            all hedged  -2.68  68  -1.23  74  -1.80  142 -0.378 -0.120 +0.209 -0.101 -0.137 False
QQQ    7  5                            all hedged  -2.83 144  -1.18 147  -1.85  291 -0.422 -0.124 +0.291 -0.089 -0.133 False
QQQ    7 10                  cheap IV rank hedged  -2.34  37  -1.70  31  -1.88   68 -0.391 -0.156 +0.154 -0.134 -0.164 False
QQQ   30 10                  cheap IV rank hedged  -2.18  37  -1.58  30  -1.90   67 -0.254 -0.102 +0.104 -0.086 -0.105 False
QQQ   30  5                  cheap IV rank    raw  -1.98  77  -1.88  63  -1.92  140 -0.210 -0.093 +0.154 -0.063 -0.084 False
QQQ   30  5                   rich IV/RV20 hedged  -1.85  22  -1.77  36  -1.95   58 -0.200 -0.084 +0.054 -0.072 -0.086 False
QQQ    7  5                  cheap IV rank hedged  -2.46  71  -1.64  58  -2.05  129 -0.468 -0.180 +0.219 -0.139 -0.183 False
QQQ   30  5 front cheap IV7/IV30 bottom20% hedged  -2.38  37  -1.88  33  -2.13   70 -0.201 -0.089 +0.054 -0.078 -0.093 False
QQQ    7  1                   cheap IV/HAR    raw  -3.01  91  -1.62 144  -2.19  235 -0.222 -0.122 +0.160 -0.069 -0.099 False
QQQ    7  1                   cheap IV/HAR hedged  -3.07  91  -1.80 144  -2.32  235 -0.219 -0.122 +0.161 -0.072 -0.101 False
QQQ   30  1                    rich IV/HAR hedged  -1.78  19  -3.06 188  -2.41  207 -0.085 -0.033 +0.026 -0.027 -0.037 False
QQQ   30  5                            all    raw  -3.05 149  -1.61 148  -2.44  297 -0.217 -0.095 +0.163 -0.056 -0.082 False
QQQ   30  1                    rich IV/HAR    raw  -1.70  19  -3.16 188  -2.46  207 -0.087 -0.033 +0.029 -0.027 -0.037 False
QQQ   30  5                  cheap IV rank hedged  -2.82  77  -2.14  63  -2.60  140 -0.198 -0.067 +0.078 -0.060 -0.074 False
QQQ   30  1                   cheap IV/HAR    raw  -2.88  57  -2.54 115  -2.64  172 -0.092 -0.040 +0.037 -0.033 -0.042 False
QQQ    7  1           shock day |r| top10% hedged  -3.27  48  -2.08  50  -2.70   98 -0.243 -0.159 +0.037 -0.123 -0.145 False
QQQ    7  1           shock day |r| top10%    raw  -3.27  48  -2.06  50  -2.70   98 -0.247 -0.156 +0.048 -0.121 -0.143 False
QQQ   30  1           shock day |r| top10% hedged  -3.55  48  -1.83  50  -2.71   98 -0.123 -0.063 +0.009 -0.058 -0.068 False
QQQ   30  1           shock day |r| top10%    raw  -3.52  48  -1.88  50  -2.73   98 -0.124 -0.065 +0.014 -0.058 -0.067 False
QQQ   30  1                   cheap IV/HAR hedged  -2.88  57  -2.71 115  -2.73  172 -0.100 -0.039 +0.036 -0.034 -0.043 False
QQQ    7  1                    VIX 5d jump hedged  -3.67 123  -2.09 140  -2.86  263 -0.233 -0.102 +0.143 -0.076 -0.101 False
QQQ    7  1                    VIX 5d jump    raw  -3.68 123  -2.09 140  -2.87  263 -0.235 -0.106 +0.128 -0.076 -0.102 False
QQQ    7  1                   rich IV/RV20 hedged  -3.45  83  -2.50 139  -2.92  222 -0.231 -0.105 +0.075 -0.084 -0.110 False
QQQ    7  1                   rich IV/RV20    raw  -3.43  83  -2.51 139  -2.92  222 -0.232 -0.107 +0.080 -0.083 -0.109 False
QQQ    7  1                  cheap IV/RV20    raw  -3.34 152  -2.54 175  -2.95  327 -0.219 -0.110 +0.125 -0.069 -0.095 False
QQQ   30  5                            all hedged  -4.61 149  -1.98 148  -2.95  297 -0.182 -0.063 +0.086 -0.051 -0.069 False
QQQ    7  1                  cheap IV/RV20 hedged  -3.22 152  -2.74 175  -2.99  327 -0.219 -0.109 +0.128 -0.070 -0.096 False
QQQ    7  1 front cheap IV7/IV30 bottom20%    raw  -4.72 178  -2.11 175  -3.36  353 -0.232 -0.129 +0.085 -0.087 -0.119 False
QQQ    7  1 front cheap IV7/IV30 bottom20% hedged  -4.85 178  -2.18 175  -3.44  353 -0.232 -0.129 +0.065 -0.088 -0.119 False
QQQ   30  1                  cheap IV/RV20 hedged  -4.37 123  -2.96 164  -3.66  287 -0.095 -0.047 +0.038 -0.036 -0.045 False
QQQ   30  1                    VIX 5d jump hedged  -4.75 123  -2.49 140  -3.68  263 -0.123 -0.050 +0.030 -0.048 -0.059 False
QQQ   30  1                  cheap IV/RV20    raw  -4.44 123  -2.99 164  -3.71  287 -0.096 -0.046 +0.036 -0.036 -0.045 False
QQQ   30  1                    VIX 5d jump    raw  -4.77 123  -2.54 140  -3.72  263 -0.121 -0.051 +0.022 -0.047 -0.058 False
QQQ   30  1                   rich IV/RV20    raw  -4.64 107  -3.74 161  -4.21  268 -0.121 -0.048 +0.017 -0.049 -0.057 False
QQQ   30  1                   rich IV/RV20 hedged  -4.65 107  -3.80 161  -4.24  268 -0.122 -0.045 +0.014 -0.049 -0.058 False
QQQ    7  1                  cheap IV rank    raw  -6.23 386  -3.34 297  -4.84  683 -0.230 -0.119 +0.109 -0.081 -0.108 False
QQQ   30  1 front cheap IV7/IV30 bottom20% hedged  -5.94 178  -3.63 175  -4.89  353 -0.105 -0.047 +0.007 -0.047 -0.055 False
QQQ   30  1 front cheap IV7/IV30 bottom20%    raw  -5.93 178  -3.65 175  -4.89  353 -0.102 -0.048 +0.008 -0.047 -0.055 False
QQQ    7  1                  cheap IV rank hedged  -6.27 386  -3.46 297  -4.92  683 -0.228 -0.119 +0.102 -0.082 -0.109 False
QQQ    7  1                            all    raw  -8.99 749  -4.23 744  -6.42 1493 -0.225 -0.104 +0.127 -0.070 -0.097 False
QQQ    7  1                            all hedged  -9.01 749  -4.32 744  -6.48 1493 -0.226 -0.104 +0.127 -0.070 -0.098 False
QQQ   30  1                  cheap IV rank    raw  -7.95 389  -5.43 320  -6.74  709 -0.100 -0.045 +0.024 -0.041 -0.049 False
QQQ   30  1                  cheap IV rank hedged  -8.05 389  -5.49 320  -6.82  709 -0.100 -0.045 +0.022 -0.041 -0.049 False
QQQ   30  1                            all hedged -14.12 752  -6.76 744 -10.19 1496 -0.101 -0.045 +0.026 -0.040 -0.049 False
QQQ   30  1                            all    raw -14.08 752  -6.82 744 -10.23 1496 -0.101 -0.045 +0.025 -0.040 -0.049 False
QQQ    7  1              corr break < -0.3    raw    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
QQQ    7  1              corr break < -0.3 hedged    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
QQQ    7  1 front cheap + FOMC inside hold    raw    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
QQQ    7  1 front cheap + FOMC inside hold hedged    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
QQQ    7  5              corr break < -0.3    raw    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
QQQ    7  5              corr break < -0.3 hedged    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
QQQ    7 10              corr break < -0.3    raw    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
QQQ    7 10              corr break < -0.3 hedged    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
QQQ   30  1              corr break < -0.3    raw    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
QQQ   30  1              corr break < -0.3 hedged    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
QQQ   30  1 front cheap + FOMC inside hold    raw    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
QQQ   30  1 front cheap + FOMC inside hold hedged    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
QQQ   30  5              corr break < -0.3    raw    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
QQQ   30  5              corr break < -0.3 hedged    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
QQQ   30 10              corr break < -0.3    raw    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
QQQ   30 10              corr break < -0.3 hedged    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
```
