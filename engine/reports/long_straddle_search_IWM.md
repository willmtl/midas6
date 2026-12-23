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
IWM 15:50 NBBO, 1751 sessions; Sharpe annualized on h-session blocks (cash when off); pass (Sharpe >= 3 both halves): 0 of 180
 tk  dte  h                         signal    leg    sh1  n1    sh2  n2     sh    n    q10    q50    q90   mean   trim  pass
IWM    7  5 front cheap + FOMC inside hold    raw   0.51   1  -0.58   0   0.32    1 -0.259 -0.064 +0.792 +0.156 -0.025 False
IWM   30  5 front cheap + FOMC inside hold    raw   0.43   1  -0.58   0   0.26    1 -0.139 -0.009 +0.301 +0.051 -0.017 False
IWM   30 10              corr break < -0.3    raw  -0.61   9   0.61   4   0.24   13 -0.327 -0.105 +0.569 +0.066 -0.014 False
IWM   30 10              corr break < -0.3 hedged  -0.66   9   0.79   4   0.20   13 -0.189 -0.022 +0.339 +0.028 -0.003 False
IWM   30  5              corr break < -0.3    raw  -0.26  20   0.63   8   0.19   28 -0.192 -0.068 +0.370 +0.037 -0.023 False
IWM   30  5 front cheap + FOMC inside hold hedged   0.36   1  -0.58   0   0.19    1 -0.110 -0.013 +0.121 -0.000 -0.040 False
IWM   30  5              corr break < -0.3 hedged  -0.52  20   0.75   8   0.15   28 -0.165 -0.004 +0.236 +0.013 -0.014 False
IWM    7 10              corr break < -0.3 hedged  -0.87   8   0.66   4   0.01   12 -0.298 -0.127 +0.342 -0.021 -0.061 False
IWM    7 10              corr break < -0.3    raw  -0.59   8   0.53   4  -0.00   12 -0.576 -0.207 +0.917 +0.018 -0.099 False
IWM   30 10 front cheap + FOMC inside hold    raw   0.45   5  -0.72   2  -0.01    7 -0.301 -0.100 +0.517 +0.005 -0.051 False
IWM   30 10                   cheap IV/HAR    raw   0.33  11  -1.03   6  -0.07   17 -0.322 -0.106 +0.324 -0.035 -0.082 False
IWM    7  5 front cheap + FOMC inside hold hedged  -0.12   1  -0.58   0  -0.17    1 -0.197 -0.105 +0.283 -0.006 -0.098 False
IWM   30 10                    rich IV/HAR hedged  -0.58   1  -0.21  26  -0.18   27 -0.204 -0.062 +0.196 -0.029 -0.062 False
IWM    7 10 front cheap + FOMC inside hold    raw   0.08   4  -0.75   2  -0.18    6 -0.553 -0.210 +0.641 -0.079 -0.142 False
IWM    7 10                    rich IV/HAR hedged  -0.80   0  -0.26  21  -0.19   21 -0.287 -0.112 +0.295 -0.043 -0.090 False
IWM   30  5               FOMC inside hold    raw   0.06  24  -0.62  24  -0.23   48 -0.209 -0.086 +0.260 -0.024 -0.058 False
IWM   30 10           FOMC 1 session ahead hedged  -0.58   1  -0.54   3  -0.25    4 -0.200 -0.111 +0.194 -0.049 -0.077 False
IWM   30  5           FOMC 1 session ahead    raw  -0.58   7  -0.37   6  -0.27   13 -0.212 -0.071 +0.193 -0.023 -0.055 False
IWM   30  5                   cheap IV/HAR    raw  -0.12  21  -1.06  15  -0.31   36 -0.216 -0.090 +0.214 -0.030 -0.062 False
IWM   30 10                  cheap IV/RV20    raw  -0.08  15  -1.01  12  -0.36   27 -0.362 -0.172 +0.397 -0.059 -0.116 False
IWM   30  5                    rich IV/HAR hedged  -0.58   1  -0.46  43  -0.39   44 -0.164 -0.047 +0.115 -0.025 -0.049 False
IWM   30 10 front cheap + FOMC inside hold hedged  -0.03   5  -0.71   2  -0.39    7 -0.223 -0.097 +0.226 -0.058 -0.080 False
IWM   30  5           FOMC 1 session ahead hedged  -0.58   7  -0.35   6  -0.39   13 -0.162 -0.011 +0.091 -0.025 -0.042 False
IWM   30 10                   cheap IV/HAR hedged  -0.12  11  -0.99   6  -0.41   17 -0.246 -0.091 +0.141 -0.056 -0.081 False
IWM   30 10           shock day |r| top10%    raw  -0.67   5  -0.60   2  -0.43    7 -0.376 -0.213 +0.240 -0.144 -0.178 False
IWM   30 10 front cheap IV7/IV30 bottom20%    raw  -0.21  24  -0.84  29  -0.45   53 -0.325 -0.164 +0.386 -0.049 -0.103 False
IWM   30 10      cheap IV/HAR + |r| top20%    raw  -0.58   0  -0.65   2  -0.46    2 -0.332 -0.212 +0.133 -0.152 -0.178 False
IWM   30  5              VIX backwardation hedged  -0.73   5  -0.40  12  -0.46   17 -0.233 -0.065 +0.070 -0.048 -0.083 False
IWM   30 10           FOMC 1 session ahead    raw  -0.58   1  -0.58   3  -0.47    4 -0.344 -0.207 +0.163 -0.119 -0.179 False
IWM   30  5           shock day |r| top10% hedged  -1.05  10  -0.11   7  -0.47   17 -0.192 -0.084 +0.058 -0.062 -0.088 False
IWM    7 10                   cheap IV/HAR    raw  -0.11  11  -0.93  10  -0.47   21 -0.550 -0.220 +0.488 -0.111 -0.180 False
IWM    7 10           FOMC 1 session ahead hedged  -0.58   1  -0.57   3  -0.48    4 -0.327 -0.188 +0.305 -0.100 -0.152 False
IWM   30  5                   rich IV/RV20    raw  -1.34  16  -0.14  37  -0.49   53 -0.207 -0.095 +0.142 -0.039 -0.081 False
IWM    7 10 front cheap + FOMC inside hold hedged  -0.06   4  -0.92   2  -0.49    6 -0.347 -0.163 +0.272 -0.114 -0.149 False
IWM    7 10           FOMC 1 session ahead    raw  -0.58   1  -0.58   3  -0.51    4 -0.651 -0.411 +0.307 -0.277 -0.359 False
IWM   30  5                    rich IV/HAR    raw  -0.58   1  -0.66  43  -0.52   44 -0.223 -0.076 +0.170 -0.037 -0.075 False
IWM    7 10           shock day |r| top10% hedged  -0.82   4  -0.61   2  -0.53    6 -0.396 -0.161 +0.152 -0.147 -0.177 False
IWM   30  5              VIX backwardation    raw  -0.95   5  -0.73  12  -0.56   17 -0.271 -0.116 +0.126 -0.075 -0.113 False
IWM    7 10      cheap IV/HAR + |r| top20% hedged  -0.58   1  -0.81   2  -0.56    3 -0.399 -0.169 +0.096 -0.169 -0.213 False
IWM    7 10      cheap IV/HAR + |r| top20%    raw  -0.58   1  -0.68   2  -0.57    3 -0.644 -0.346 +0.217 -0.280 -0.325 False
IWM    7  5           shock day |r| top10% hedged  -1.10   9  -0.31   7  -0.58   16 -0.459 -0.241 +0.090 -0.177 -0.228 False
IWM   30 10                    rich IV/HAR    raw  -0.58   1  -0.68  26  -0.59   27 -0.321 -0.146 +0.282 -0.067 -0.105 False
IWM    7 10           shock day |r| top10%    raw  -0.82   4  -0.47   2  -0.59    6 -0.616 -0.383 +0.231 -0.267 -0.317 False
IWM    7 10                    rich IV/HAR    raw  -0.61   0  -0.83  21  -0.60   21 -0.562 -0.217 +0.464 -0.115 -0.169 False
IWM    7 10                   cheap IV/HAR hedged  -0.43  11  -1.03  10  -0.61   21 -0.359 -0.141 +0.168 -0.096 -0.136 False
IWM   30  5                   cheap IV/HAR hedged  -0.12  21  -1.38  15  -0.62   36 -0.182 -0.060 +0.140 -0.032 -0.055 False
IWM   30 10      cheap IV/HAR + |r| top20% hedged  -0.58   0  -0.79   2  -0.64    2 -0.293 -0.151 +0.050 -0.121 -0.146 False
IWM   30 10                   rich IV/RV20    raw  -1.17   8  -0.51  19  -0.64   27 -0.343 -0.174 +0.263 -0.089 -0.141 False
IWM   30 10               FOMC inside hold    raw  -0.15  24  -1.27  24  -0.65   48 -0.344 -0.180 +0.389 -0.073 -0.121 False
IWM   30 10           shock day |r| top10% hedged  -0.82   5  -0.66   2  -0.66    7 -0.298 -0.097 +0.067 -0.099 -0.122 False
IWM    7  5           FOMC 1 session ahead hedged  -0.58   5  -0.77   6  -0.67   11 -0.375 -0.203 +0.040 -0.160 -0.188 False
IWM    7  5           FOMC 1 session ahead    raw  -0.53   5  -0.81   6  -0.67   11 -0.648 -0.385 +0.312 -0.267 -0.313 False
IWM    7  5      cheap IV/HAR + |r| top20%    raw  -0.58   1  -0.77   6  -0.68    7 -0.634 -0.311 +0.214 -0.246 -0.300 False
IWM    7 10              VIX backwardation    raw  -0.58   4  -0.70   6  -0.69   10 -0.618 -0.236 +0.284 -0.211 -0.269 False
IWM   30  5                  cheap IV/RV20    raw  -0.83  29  -1.05  26  -0.71   55 -0.220 -0.110 +0.198 -0.052 -0.084 False
IWM   30 10              VIX backwardation    raw  -0.58   4  -0.79   6  -0.71   10 -0.351 -0.188 +0.152 -0.141 -0.176 False
IWM   30 10                   rich IV/RV20 hedged  -0.83   8  -0.46  19  -0.72   27 -0.237 -0.082 +0.169 -0.050 -0.074 False
IWM    7  1              VIX backwardation    raw  -1.07  17  -0.67  58  -0.72   75 -0.248 -0.092 +0.244 -0.041 -0.072 False
IWM    7  1               FOMC inside hold    raw  -0.30  24  -1.08  24  -0.72   48 -0.229 -0.100 +0.093 -0.055 -0.099 False
IWM    7  1           FOMC 1 session ahead    raw  -0.30  24  -1.08  24  -0.72   48 -0.229 -0.100 +0.093 -0.055 -0.099 False
IWM    7  5      cheap IV/HAR + |r| top20% hedged  -0.58   1  -0.91   6  -0.74    7 -0.483 -0.242 +0.133 -0.198 -0.237 False
IWM    7 10                  cheap IV/RV20    raw  -0.89  15  -1.09  14  -0.74   29 -0.610 -0.296 +0.387 -0.181 -0.241 False
IWM   30  5               FOMC inside hold hedged  -0.68  24  -0.96  24  -0.75   48 -0.160 -0.053 +0.120 -0.036 -0.051 False
IWM   30  5                   rich IV/RV20 hedged  -1.37  16  -0.29  37  -0.76   53 -0.161 -0.062 +0.118 -0.033 -0.054 False
IWM    7  1               FOMC inside hold hedged  -0.35  24  -1.09  24  -0.76   48 -0.230 -0.100 +0.079 -0.058 -0.101 False
IWM    7  1           FOMC 1 session ahead hedged  -0.35  24  -1.09  24  -0.76   48 -0.230 -0.100 +0.079 -0.058 -0.101 False
IWM    7 10 front cheap IV7/IV30 bottom20%    raw  -0.50  21  -1.03  29  -0.77   50 -0.601 -0.297 +0.442 -0.153 -0.230 False
IWM   30 10              VIX backwardation hedged  -0.54   4  -0.94   6  -0.78   10 -0.283 -0.118 +0.089 -0.093 -0.127 False
IWM    7  5              VIX backwardation hedged  -0.90   4  -0.78  12  -0.78   16 -0.404 -0.216 +0.116 -0.149 -0.204 False
IWM    7  5                    rich IV/HAR hedged  -0.75   1  -1.01  29  -0.80   30 -0.438 -0.171 +0.192 -0.120 -0.182 False
IWM    7 10              VIX backwardation hedged  -0.73   4  -0.94   6  -0.81   10 -0.340 -0.191 +0.092 -0.137 -0.184 False
IWM    7  1              VIX backwardation hedged  -1.31  17  -0.78  58  -0.84   75 -0.246 -0.096 +0.211 -0.047 -0.077 False
IWM   30 10                    VIX 5d jump    raw  -0.94  10  -0.83  12  -0.87   22 -0.368 -0.172 +0.254 -0.113 -0.146 False
IWM   30  5      cheap IV/HAR + |r| top20% hedged  -0.34   3  -1.23   6  -0.88    9 -0.193 -0.110 -0.005 -0.100 -0.115 False
IWM   30 10                  cheap IV rank    raw  -0.86  28  -0.96  34  -0.89   62 -0.342 -0.189 +0.303 -0.087 -0.138 False
IWM    7  5              corr break < -0.3 hedged  -0.97  18  -0.52   6  -0.90   24 -0.400 -0.103 +0.225 -0.093 -0.127 False
IWM   30  1              VIX backwardation    raw  -1.43  17  -0.91  58  -0.91   75 -0.103 -0.038 +0.062 -0.024 -0.038 False
IWM   30  5      cheap IV/HAR + |r| top20%    raw  -0.58   3  -1.18   6  -0.93    9 -0.237 -0.130 +0.018 -0.124 -0.138 False
IWM    7  5              corr break < -0.3    raw  -0.98  18  -1.12   6  -0.96   24 -0.594 -0.322 +0.493 -0.170 -0.238 False
IWM   30  1              VIX backwardation hedged  -1.69  17  -0.94  58  -0.96   75 -0.101 -0.043 +0.049 -0.026 -0.042 False
IWM    7 10                   rich IV/RV20 hedged  -1.06   8  -0.88  18  -0.96   26 -0.364 -0.153 +0.241 -0.111 -0.143 False
IWM   30 10                  cheap IV/RV20 hedged  -0.61  15  -1.47  12  -0.99   27 -0.261 -0.108 +0.118 -0.081 -0.106 False
IWM   30  1           FOMC 1 session ahead    raw  -0.82  24  -1.14  24  -0.99   48 -0.077 -0.035 +0.022 -0.024 -0.037 False
IWM   30  1               FOMC inside hold    raw  -0.82  24  -1.14  24  -0.99   48 -0.077 -0.035 +0.022 -0.024 -0.037 False
IWM   30 10                    VIX 5d jump hedged  -1.12  10  -0.65  12  -1.00   22 -0.255 -0.102 +0.115 -0.074 -0.102 False
IWM   30  5                    VIX 5d jump hedged  -1.56  23  -0.53  25  -1.00   48 -0.192 -0.071 +0.068 -0.053 -0.079 False
IWM    7  1              corr break < -0.3 hedged  -1.91  96  -0.03  36  -1.01  132 -0.210 -0.081 +0.152 -0.040 -0.073 False
IWM   30 10 front cheap IV7/IV30 bottom20% hedged  -0.86  24  -1.11  29  -1.02   53 -0.242 -0.081 +0.144 -0.058 -0.079 False
IWM   30  1           FOMC 1 session ahead hedged  -0.96  24  -1.08  24  -1.02   48 -0.078 -0.038 +0.021 -0.025 -0.039 False
IWM   30  1               FOMC inside hold hedged  -0.96  24  -1.08  24  -1.02   48 -0.078 -0.038 +0.021 -0.025 -0.039 False
IWM    7  5              VIX backwardation    raw  -1.02   4  -1.33  12  -1.02   16 -0.629 -0.406 +0.180 -0.294 -0.339 False
IWM    7 10                    VIX 5d jump    raw  -1.23  10  -0.89  11  -1.03   21 -0.629 -0.299 +0.319 -0.221 -0.272 False
IWM    7  1              corr break < -0.3    raw  -2.02  96  -0.00  36  -1.03  132 -0.216 -0.078 +0.124 -0.042 -0.074 False
IWM    7 10                    VIX 5d jump hedged  -1.12  10  -0.72  11  -1.05   21 -0.354 -0.170 +0.179 -0.119 -0.159 False
IWM   30 10               FOMC inside hold hedged  -0.85  24  -1.17  24  -1.07   48 -0.213 -0.094 +0.155 -0.060 -0.080 False
IWM    7  5               FOMC inside hold    raw  -0.41  21  -1.72  21  -1.10   42 -0.601 -0.325 +0.484 -0.181 -0.253 False
IWM    7 10                  cheap IV/RV20 hedged  -0.81  15  -1.46  14  -1.13   29 -0.391 -0.165 +0.114 -0.142 -0.176 False
IWM    7 10 front cheap IV7/IV30 bottom20% hedged  -1.15  21  -1.27  29  -1.14   50 -0.377 -0.131 +0.169 -0.107 -0.137 False
IWM    7 10                   rich IV/RV20    raw  -1.14   8  -1.32  18  -1.15   26 -0.623 -0.351 +0.245 -0.241 -0.305 False
IWM    7  5           shock day |r| top10%    raw  -1.32   9  -1.00   7  -1.16   16 -0.650 -0.465 +0.250 -0.328 -0.378 False
IWM   30  5           shock day |r| top10%    raw  -1.33  10  -1.00   7  -1.17   17 -0.251 -0.140 +0.052 -0.112 -0.128 False
IWM    7  5                    rich IV/HAR    raw  -0.81   1  -1.57  29  -1.17   30 -0.658 -0.391 +0.306 -0.253 -0.329 False
IWM    7 10               FOMC inside hold    raw  -0.98  19  -1.59  24  -1.19   43 -0.647 -0.330 +0.431 -0.206 -0.270 False
IWM    7  5                   cheap IV/HAR    raw  -1.04  10  -1.27  26  -1.20   36 -0.626 -0.314 +0.460 -0.183 -0.240 False
IWM   30  5                    VIX 5d jump    raw  -1.42  23  -0.86  25  -1.20   48 -0.240 -0.116 +0.112 -0.073 -0.107 False
IWM    7  5                   cheap IV/HAR hedged  -1.08  10  -1.74  26  -1.22   36 -0.448 -0.177 +0.175 -0.130 -0.175 False
IWM    7  5                   rich IV/RV20 hedged  -1.34  18  -1.37  28  -1.22   46 -0.406 -0.186 +0.114 -0.152 -0.196 False
IWM    7  5                    VIX 5d jump hedged  -1.47  22  -1.13  23  -1.24   45 -0.401 -0.184 +0.112 -0.137 -0.186 False
IWM   30 10                            all    raw  -1.30  75  -1.22  74  -1.24  149 -0.346 -0.177 +0.321 -0.077 -0.128 False
IWM   30  1              corr break < -0.3    raw  -2.60  96   0.19  36  -1.27  132 -0.087 -0.032 +0.052 -0.021 -0.033 False
IWM    7  5 front cheap IV7/IV30 bottom20%    raw  -1.18  43  -2.13  52  -1.28   95 -0.609 -0.315 +0.406 -0.185 -0.251 False
IWM   30  5                  cheap IV/RV20 hedged  -1.02  29  -1.79  26  -1.28   55 -0.191 -0.081 +0.101 -0.062 -0.081 False
IWM    7 10               FOMC inside hold hedged  -1.21  19  -1.79  24  -1.34   43 -0.345 -0.175 +0.208 -0.123 -0.157 False
IWM   30  5                  cheap IV rank    raw  -1.10  60  -1.57  70  -1.34  130 -0.200 -0.098 +0.155 -0.053 -0.083 False
IWM   30  1              corr break < -0.3 hedged  -2.68  96   0.17  36  -1.35  132 -0.085 -0.032 +0.055 -0.021 -0.033 False
IWM    7  1      cheap IV/HAR + |r| top20% hedged  -0.51   3  -1.87  29  -1.36   32 -0.224 -0.138 +0.109 -0.096 -0.118 False
IWM    7  1      cheap IV/HAR + |r| top20%    raw  -0.54   3  -1.88  29  -1.37   32 -0.225 -0.128 +0.103 -0.095 -0.117 False
IWM    7  5                  cheap IV/RV20    raw  -1.52  28  -1.51  31  -1.39   59 -0.626 -0.355 +0.372 -0.203 -0.272 False
IWM    7 10                  cheap IV rank    raw  -1.41  30  -1.32  31  -1.42   61 -0.610 -0.329 +0.407 -0.196 -0.268 False
IWM    7  5                  cheap IV/RV20 hedged  -1.13  28  -2.11  31  -1.44   59 -0.448 -0.218 +0.199 -0.158 -0.203 False
IWM    7  5                    VIX 5d jump    raw  -1.18  22  -1.75  23  -1.48   45 -0.626 -0.350 +0.268 -0.229 -0.294 False
IWM   30  1      cheap IV/HAR + |r| top20%    raw  -0.57   8  -2.09  28  -1.48   36 -0.120 -0.070 +0.033 -0.054 -0.066 False
IWM   30 10                  cheap IV rank hedged  -1.64  28  -1.34  34  -1.49   62 -0.246 -0.101 +0.127 -0.073 -0.095 False
IWM   30  1      cheap IV/HAR + |r| top20% hedged  -0.68   8  -2.04  28  -1.50   36 -0.117 -0.068 +0.030 -0.055 -0.067 False
IWM    7  5                   rich IV/RV20    raw  -1.06  18  -1.96  28  -1.53   46 -0.634 -0.389 +0.220 -0.267 -0.333 False
IWM    7 10                  cheap IV rank hedged  -1.82  30  -1.41  31  -1.56   61 -0.358 -0.154 +0.143 -0.123 -0.155 False
IWM    7  5 front cheap IV7/IV30 bottom20% hedged  -1.61  43  -1.54  52  -1.57   95 -0.427 -0.179 +0.234 -0.125 -0.167 False
IWM    7  5               FOMC inside hold hedged  -1.18  21  -2.05  21  -1.57   42 -0.387 -0.190 +0.088 -0.151 -0.183 False
IWM   30  1           shock day |r| top10%    raw  -2.09  36  -1.23  36  -1.66   72 -0.114 -0.056 +0.066 -0.043 -0.055 False
IWM   30  1           shock day |r| top10% hedged  -2.09  36  -1.27  36  -1.67   72 -0.115 -0.059 +0.069 -0.045 -0.058 False
IWM    7  1                    rich IV/HAR    raw  -0.82   8  -2.27 172  -1.67  180 -0.214 -0.078 +0.144 -0.053 -0.077 False
IWM   30 10                            all hedged  -2.11  75  -1.45  74  -1.68  149 -0.244 -0.088 +0.140 -0.059 -0.084 False
IWM    7  1                    rich IV/HAR hedged  -0.65   8  -2.36 172  -1.71  180 -0.219 -0.086 +0.145 -0.054 -0.079 False
IWM    7  1           shock day |r| top10%    raw  -2.25  36  -1.32  36  -1.74   72 -0.251 -0.137 +0.218 -0.092 -0.115 False
IWM   30  5                  cheap IV rank hedged  -1.69  60  -1.97  70  -1.77  130 -0.172 -0.069 +0.100 -0.048 -0.064 False
IWM    7  1           shock day |r| top10% hedged  -2.23  36  -1.40  36  -1.78   72 -0.252 -0.141 +0.197 -0.095 -0.119 False
IWM   30  5 front cheap IV7/IV30 bottom20%    raw  -1.63  46  -2.00  55  -1.80  101 -0.198 -0.099 +0.135 -0.064 -0.086 False
IWM   30  5                            all    raw  -1.42 151  -1.62 148  -1.81  299 -0.209 -0.096 +0.162 -0.048 -0.080 False
IWM    7  1                   rich IV/RV20    raw  -2.46  83  -1.76 152  -1.92  235 -0.211 -0.088 +0.116 -0.055 -0.082 False
IWM   30  5 front cheap IV7/IV30 bottom20% hedged  -1.95  46  -1.90  55  -1.95  101 -0.175 -0.070 +0.078 -0.056 -0.071 False
IWM    7  1                   rich IV/RV20 hedged  -2.58  83  -1.87 152  -2.03  235 -0.217 -0.088 +0.118 -0.057 -0.084 False
IWM    7 10                            all    raw  -2.06  67  -1.60  72  -2.04  139 -0.612 -0.320 +0.413 -0.190 -0.258 False
IWM   30  1                   cheap IV/HAR    raw  -2.16 115  -2.11  75  -2.13  190 -0.104 -0.049 +0.049 -0.033 -0.047 False
IWM    7 10                            all hedged  -2.39  67  -2.04  72  -2.14  139 -0.365 -0.148 +0.182 -0.110 -0.146 False
IWM    7  5                  cheap IV rank hedged  -2.08  54  -2.27  54  -2.19  108 -0.405 -0.177 +0.154 -0.139 -0.174 False
IWM    7  5                  cheap IV rank    raw  -1.85  54  -2.58  54  -2.24  108 -0.596 -0.316 +0.335 -0.207 -0.266 False
IWM   30  5                            all hedged  -2.53 151  -2.02 148  -2.25  299 -0.172 -0.064 +0.103 -0.042 -0.062 False
IWM   30  1                   cheap IV/HAR hedged  -2.45 115  -2.05  75  -2.26  190 -0.104 -0.047 +0.039 -0.034 -0.047 False
IWM   30  1                    rich IV/HAR    raw  -1.11   6  -3.13 205  -2.31  211 -0.087 -0.034 +0.039 -0.027 -0.037 False
IWM   30  1                    rich IV/HAR hedged  -0.96   6  -3.25 205  -2.36  211 -0.085 -0.035 +0.034 -0.028 -0.038 False
IWM    7  1                    VIX 5d jump    raw  -2.59 123  -2.44 140  -2.49  263 -0.224 -0.098 +0.133 -0.064 -0.087 False
IWM    7  1                   cheap IV/HAR    raw  -2.50 102  -2.63 141  -2.54  243 -0.227 -0.112 +0.115 -0.075 -0.104 False
IWM    7  1                   cheap IV/HAR hedged  -2.74 102  -2.59 141  -2.60  243 -0.225 -0.116 +0.130 -0.075 -0.102 False
IWM    7  1                    VIX 5d jump hedged  -2.77 123  -2.54 140  -2.62  263 -0.226 -0.098 +0.130 -0.066 -0.089 False
IWM   30  1                   rich IV/RV20    raw  -2.92  79  -2.85 203  -2.84  282 -0.088 -0.032 +0.035 -0.028 -0.037 False
IWM   30  1                    VIX 5d jump    raw  -3.14 123  -2.64 140  -2.86  263 -0.095 -0.039 +0.043 -0.031 -0.041 False
IWM   30  1                    VIX 5d jump hedged  -3.18 123  -2.62 140  -2.87  263 -0.099 -0.040 +0.047 -0.032 -0.043 False
IWM   30  1                   rich IV/RV20 hedged  -2.88  79  -3.00 203  -2.92  282 -0.090 -0.034 +0.034 -0.029 -0.038 False
IWM    7  5                            all hedged  -2.84 140  -3.08 136  -3.03  276 -0.414 -0.174 +0.197 -0.124 -0.168 False
IWM    7  5                            all    raw  -2.60 140  -3.45 136  -3.30  276 -0.612 -0.327 +0.409 -0.193 -0.261 False
IWM    7  1                  cheap IV/RV20 hedged  -3.07 178  -3.84 146  -3.33  324 -0.217 -0.109 +0.095 -0.076 -0.101 False
IWM    7  1                  cheap IV/RV20    raw  -3.07 178  -3.89 146  -3.36  324 -0.219 -0.109 +0.096 -0.077 -0.102 False
IWM   30  1                  cheap IV/RV20    raw  -3.18 144  -3.96 128  -3.51  272 -0.104 -0.045 +0.024 -0.040 -0.050 False
IWM   30  1                  cheap IV/RV20 hedged  -3.35 144  -3.94 128  -3.61  272 -0.103 -0.046 +0.024 -0.040 -0.050 False
IWM    7  1 front cheap IV7/IV30 bottom20% hedged  -3.69 212  -3.88 248  -3.78  460 -0.216 -0.108 +0.122 -0.074 -0.099 False
IWM    7  1 front cheap IV7/IV30 bottom20%    raw  -3.71 212  -3.94 248  -3.83  460 -0.220 -0.108 +0.119 -0.074 -0.099 False
IWM    7  1                  cheap IV rank hedged  -4.41 335  -4.23 275  -4.32  610 -0.211 -0.100 +0.115 -0.070 -0.094 False
IWM    7  1                  cheap IV rank    raw  -4.41 335  -4.35 275  -4.38  610 -0.215 -0.102 +0.111 -0.070 -0.094 False
IWM    7  1                            all    raw  -5.59 753  -5.91 744  -5.75 1497 -0.212 -0.095 +0.125 -0.061 -0.087 False
IWM    7  1                            all hedged  -5.81 753  -5.97 744  -5.90 1497 -0.211 -0.094 +0.125 -0.062 -0.088 False
IWM   30  1                  cheap IV rank hedged  -6.04 319  -5.94 314  -5.99  633 -0.088 -0.040 +0.024 -0.035 -0.043 False
IWM   30  1                  cheap IV rank    raw  -6.01 319  -6.04 314  -6.02  633 -0.089 -0.041 +0.023 -0.035 -0.043 False
IWM   30  1 front cheap IV7/IV30 bottom20% hedged  -6.22 212  -5.88 248  -6.04  460 -0.086 -0.041 +0.019 -0.037 -0.043 False
IWM   30  1 front cheap IV7/IV30 bottom20%    raw  -6.31 212  -5.89 248  -6.09  460 -0.087 -0.043 +0.015 -0.037 -0.043 False
IWM   30  1                            all    raw  -8.71 753  -7.61 744  -8.15 1497 -0.090 -0.038 +0.033 -0.031 -0.040 False
IWM   30  1                            all hedged  -8.92 753  -7.65 744  -8.27 1497 -0.091 -0.039 +0.033 -0.031 -0.041 False
IWM    7  1 front cheap + FOMC inside hold    raw    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
IWM    7  1 front cheap + FOMC inside hold hedged    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
IWM   30  1 front cheap + FOMC inside hold    raw    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
IWM   30  1 front cheap + FOMC inside hold hedged    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
```
