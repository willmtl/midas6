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
VXX 15:50 NBBO, 1742 sessions; Sharpe annualized on h-session blocks (cash when off); pass (Sharpe >= 3 both halves): 0 of 180
 tk  dte  h                         signal    leg    sh1  n1    sh2  n2     sh    n    q10    q50    q90   mean   trim  pass
VXX    7  5      cheap IV/HAR + |r| top20%    raw   0.58   0  -0.58   2  -0.22    2 -0.460 -0.254 +0.695 -0.085 -0.176 False
VXX    7  5      cheap IV/HAR + |r| top20% hedged   0.58   0  -0.58   2  -0.36    2 -0.373 -0.129 +0.294 -0.121 -0.168 False
VXX    7  5 front cheap + FOMC inside hold hedged  -0.10   0  -0.58   0  -0.38    0 -0.419 -0.295 +0.191 -0.181 -0.240 False
VXX    7 10      cheap IV/HAR + |r| top20%    raw  -0.58   0  -0.58   0  -0.41    0 -0.663 -0.246 +0.367 -0.198 -0.249 False
VXX    7 10      cheap IV/HAR + |r| top20% hedged  -0.58   0  -0.58   0  -0.41    0 -0.408 -0.234 +0.149 -0.189 -0.214 False
VXX    7  1 front cheap + FOMC inside hold    raw  -0.58   1  -0.29   2  -0.44    3 -0.226 -0.188 +0.031 -0.113 -0.212 False
VXX   30  5 front cheap + FOMC inside hold hedged  -0.40   0  -0.58   0  -0.45    0 -0.315 -0.180 +0.221 -0.109 -0.133 False
VXX    7 10           FOMC 1 session ahead hedged  -0.76   5  -0.45   3  -0.46    8 -0.452 -0.263 +0.223 -0.168 -0.251 False
VXX   30 10      cheap IV/HAR + |r| top20%    raw  -0.58   0  -0.59   0  -0.47    0 -0.513 -0.380 -0.039 -0.288 -0.322 False
VXX   30  5 front cheap + FOMC inside hold    raw  -0.56   0  -0.58   0  -0.49    0 -0.369 -0.219 +0.280 -0.135 -0.180 False
VXX   30 10      cheap IV/HAR + |r| top20% hedged  -0.58   0  -0.65   0  -0.51    0 -0.368 -0.261 -0.084 -0.229 -0.253 False
VXX    7  1 front cheap + FOMC inside hold hedged  -0.58   1  -0.46   2  -0.52    3 -0.227 -0.201 -0.009 -0.132 -0.217 False
VXX   30  1 front cheap + FOMC inside hold hedged  -0.58   1  -0.79   2  -0.64    3 -0.394 -0.239 -0.145 -0.264 -0.336 False
VXX   30  1 front cheap + FOMC inside hold    raw  -0.58   1  -0.79   2  -0.64    3 -0.390 -0.244 -0.147 -0.264 -0.335 False
VXX    7  5 front cheap + FOMC inside hold    raw  -0.82   0  -0.58   0  -0.66    0 -0.607 -0.410 -0.138 -0.319 -0.428 False
VXX   30  5      cheap IV/HAR + |r| top20%    raw  -0.17   1  -1.02   2  -0.67    3 -0.497 -0.239 -0.024 -0.216 -0.246 False
VXX    7 10 front cheap + FOMC inside hold hedged  -0.58   3  -0.69   1  -0.67    4 -0.544 -0.285 +0.112 -0.229 -0.266 False
VXX   30  5      cheap IV/HAR + |r| top20% hedged  -0.18   1  -1.02   2  -0.70    3 -0.515 -0.213 -0.011 -0.215 -0.240 False
VXX    7 10                    rich IV/HAR hedged  -0.81   2  -0.90  12  -0.71   14 -0.485 -0.310 +0.195 -0.200 -0.282 False
VXX    7 10                   rich IV/RV20 hedged  -1.10   9  -0.87  11  -0.72   20 -0.568 -0.280 +0.212 -0.180 -0.257 False
VXX   30 10           FOMC 1 session ahead hedged  -0.83   5  -0.67   4  -0.73    9 -0.376 -0.221 +0.053 -0.185 -0.225 False
VXX    7 10           FOMC 1 session ahead    raw  -0.89   5  -0.58   3  -0.74    8 -0.685 -0.461 +0.058 -0.397 -0.453 False
VXX    7  5           FOMC 1 session ahead hedged  -0.82   5  -0.82   8  -0.76   13 -0.463 -0.219 +0.071 -0.180 -0.238 False
VXX    7  1           FOMC 1 session ahead    raw  -0.51  24  -1.25  24  -0.77   48 -0.213 -0.108 +0.050 -0.064 -0.111 False
VXX    7  1               FOMC inside hold    raw  -0.51  24  -1.25  24  -0.77   48 -0.213 -0.108 +0.050 -0.064 -0.111 False
VXX    7 10 front cheap + FOMC inside hold    raw  -0.79   3  -0.81   1  -0.78    4 -0.728 -0.480 -0.127 -0.460 -0.494 False
VXX   30 10           FOMC 1 session ahead    raw  -0.97   5  -0.81   4  -0.80    9 -0.494 -0.333 -0.083 -0.280 -0.324 False
VXX    7  1      cheap IV/HAR + |r| top20% hedged   0.58   1  -1.34  12  -0.80   13 -0.333 -0.170 +0.179 -0.133 -0.174 False
VXX    7  1           FOMC 1 session ahead hedged  -0.60  24  -1.14  24  -0.82   48 -0.209 -0.107 +0.047 -0.059 -0.102 False
VXX    7  1               FOMC inside hold hedged  -0.60  24  -1.14  24  -0.82   48 -0.209 -0.107 +0.047 -0.059 -0.102 False
VXX    7 10              VIX backwardation hedged  -0.79   2  -1.01   5  -0.84    7 -0.480 -0.318 +0.008 -0.278 -0.311 False
VXX   30 10 front cheap + FOMC inside hold hedged  -0.78   3  -0.82   1  -0.86    4 -0.445 -0.285 +0.031 -0.232 -0.255 False
VXX    7  1      cheap IV/HAR + |r| top20%    raw   0.58   1  -1.39  12  -0.93   13 -0.332 -0.184 +0.076 -0.145 -0.182 False
VXX   30 10              VIX backwardation hedged  -0.58   2  -1.16   6  -0.93    8 -0.409 -0.298 -0.061 -0.274 -0.301 False
VXX    7 10              VIX backwardation    raw  -0.73   2  -1.25   5  -0.95    7 -0.720 -0.440 -0.153 -0.419 -0.453 False
VXX   30 10 front cheap + FOMC inside hold    raw  -0.88   3  -0.91   1  -0.96    4 -0.514 -0.390 -0.194 -0.357 -0.374 False
VXX    7  5           FOMC 1 session ahead    raw  -0.87   5  -0.87   8  -1.00   13 -0.554 -0.356 +0.038 -0.245 -0.341 False
VXX    7  5              VIX backwardation hedged  -0.82   4  -1.13  11  -1.01   15 -0.444 -0.264 -0.002 -0.282 -0.320 False
VXX    7 10           shock day |r| top10% hedged  -0.86   4  -1.20   3  -1.03    7 -0.483 -0.306 +0.057 -0.242 -0.283 False
VXX   30 10              VIX backwardation    raw  -0.70   2  -1.32   6  -1.05    8 -0.526 -0.376 -0.164 -0.333 -0.378 False
VXX   30  5           FOMC 1 session ahead hedged  -0.82   5  -1.02   8  -1.06   13 -0.346 -0.164 +0.003 -0.155 -0.179 False
VXX   30 10                    rich IV/HAR hedged  -0.80   2  -1.39  13  -1.07   15 -0.443 -0.268 +0.063 -0.205 -0.257 False
VXX   30  5           FOMC 1 session ahead    raw  -0.82   5  -1.00   8  -1.08   13 -0.366 -0.209 -0.031 -0.186 -0.224 False
VXX   30 10           shock day |r| top10% hedged  -0.91   4  -1.21   5  -1.08    9 -0.404 -0.259 -0.030 -0.224 -0.257 False
VXX    7  5              VIX backwardation    raw  -0.82   4  -1.39  11  -1.10   15 -0.593 -0.344 +0.032 -0.291 -0.343 False
VXX   30  5              VIX backwardation hedged  -0.83   4  -1.40  12  -1.16   16 -0.365 -0.257 +0.016 -0.239 -0.274 False
VXX    7 10           shock day |r| top10%    raw  -1.16   4  -1.24   3  -1.20    7 -0.657 -0.415 -0.070 -0.385 -0.424 False
VXX   30  5              VIX backwardation    raw  -0.82   4  -1.58  12  -1.22   16 -0.439 -0.290 -0.062 -0.255 -0.302 False
VXX    7  5                  cheap IV/RV20 hedged  -0.94  27  -1.76  53  -1.24   80 -0.442 -0.183 +0.197 -0.129 -0.179 False
VXX    7  5                    rich IV/HAR hedged  -1.16   7  -1.60  29  -1.25   36 -0.446 -0.242 +0.043 -0.179 -0.244 False
VXX    7  5                   cheap IV/HAR    raw  -0.93   8  -2.24  42  -1.29   50 -0.535 -0.300 +0.218 -0.187 -0.261 False
VXX   30  5           shock day |r| top10% hedged  -1.15   7  -1.45   9  -1.32   16 -0.389 -0.190 +0.036 -0.171 -0.212 False
VXX   30 10                   rich IV/RV20 hedged  -1.34  14  -1.49  11  -1.32   25 -0.466 -0.241 +0.020 -0.212 -0.256 False
VXX    7  5                   rich IV/RV20 hedged  -1.36  23  -1.11  23  -1.38   46 -0.517 -0.241 +0.196 -0.173 -0.245 False
VXX    7  5                    VIX 5d jump hedged  -1.81  20  -1.23  24  -1.38   44 -0.446 -0.229 +0.040 -0.194 -0.250 False
VXX    7  5               FOMC inside hold hedged  -1.23  24  -1.62  23  -1.38   47 -0.465 -0.174 +0.137 -0.151 -0.197 False
VXX   30 10           shock day |r| top10%    raw  -1.17   4  -1.49   5  -1.38    9 -0.486 -0.338 -0.160 -0.330 -0.351 False
VXX    7 10                  cheap IV/RV20 hedged  -0.73  11  -1.84  20  -1.42   31 -0.485 -0.205 +0.156 -0.179 -0.223 False
VXX    7 10 front cheap IV7/IV30 bottom20% hedged  -1.32  15  -1.76  15  -1.43   30 -0.537 -0.295 +0.088 -0.227 -0.285 False
VXX    7  5               FOMC inside hold    raw  -1.36  24  -1.43  23  -1.43   47 -0.555 -0.337 +0.259 -0.217 -0.306 False
VXX    7  5           shock day |r| top10% hedged  -1.32   7  -1.67   8  -1.44   15 -0.445 -0.235 +0.084 -0.206 -0.235 False
VXX    7  5                  cheap IV/RV20    raw  -1.37  27  -1.66  53  -1.47   80 -0.536 -0.247 +0.234 -0.169 -0.239 False
VXX    7 10                    VIX 5d jump hedged  -1.62  13  -1.46  12  -1.49   25 -0.489 -0.273 +0.026 -0.233 -0.282 False
VXX    7 10                    rich IV/HAR    raw  -0.67   2  -2.03  12  -1.50   14 -0.694 -0.441 -0.092 -0.412 -0.443 False
VXX   30  1      cheap IV/HAR + |r| top20% hedged  -0.48   3  -2.11  16  -1.52   19 -0.593 -0.281 -0.122 -0.319 -0.339 False
VXX    7  1              VIX backwardation    raw  -1.65  17  -1.69  58  -1.52   75 -0.369 -0.180 +0.176 -0.124 -0.172 False
VXX   30 10                  cheap IV/RV20 hedged  -0.70  11  -2.11  21  -1.53   32 -0.432 -0.201 +0.066 -0.185 -0.220 False
VXX   30  1      cheap IV/HAR + |r| top20%    raw  -0.64   3  -2.12  16  -1.54   19 -0.593 -0.286 -0.122 -0.329 -0.347 False
VXX    7 10                    VIX 5d jump    raw  -1.49  13  -1.70  12  -1.55   25 -0.685 -0.409 -0.024 -0.356 -0.399 False
VXX   30 10                    rich IV/HAR    raw  -0.72   2  -2.18  13  -1.56   15 -0.521 -0.361 -0.144 -0.341 -0.364 False
VXX    7  5           shock day |r| top10%    raw  -1.48   7  -1.93   8  -1.58   15 -0.552 -0.312 -0.034 -0.294 -0.329 False
VXX   30  5           shock day |r| top10%    raw  -1.26   7  -1.98   9  -1.58   16 -0.432 -0.240 -0.091 -0.226 -0.269 False
VXX    7  1           shock day |r| top10%    raw  -1.44  45  -1.88  79  -1.62  124 -0.366 -0.190 +0.129 -0.119 -0.177 False
VXX   30 10                    VIX 5d jump hedged  -1.71  13  -1.71  14  -1.64   27 -0.431 -0.251 -0.040 -0.238 -0.268 False
VXX    7  1              VIX backwardation hedged  -1.72  17  -1.83  58  -1.64   75 -0.346 -0.168 +0.098 -0.122 -0.163 False
VXX    7  1           shock day |r| top10% hedged  -1.53  45  -1.91  79  -1.66  124 -0.343 -0.176 +0.114 -0.112 -0.163 False
VXX   30  1           FOMC 1 session ahead    raw  -1.26  24  -2.07  24  -1.69   48 -0.389 -0.112 -0.026 -0.162 -0.188 False
VXX   30  1               FOMC inside hold    raw  -1.26  24  -2.07  24  -1.69   48 -0.389 -0.112 -0.026 -0.162 -0.188 False
VXX    7 10                   rich IV/RV20    raw  -1.78   9  -1.61  11  -1.70   20 -0.705 -0.486 -0.067 -0.413 -0.468 False
VXX    7 10                   cheap IV/HAR hedged  -1.19   6  -2.25  20  -1.71   26 -0.480 -0.253 +0.044 -0.227 -0.259 False
VXX   30 10                    VIX 5d jump    raw  -1.74  13  -1.78  14  -1.73   27 -0.525 -0.335 -0.082 -0.299 -0.334 False
VXX   30  1           FOMC 1 session ahead hedged  -1.40  24  -2.11  24  -1.73   48 -0.391 -0.103 -0.018 -0.160 -0.181 False
VXX   30  1               FOMC inside hold hedged  -1.40  24  -2.11  24  -1.73   48 -0.391 -0.103 -0.018 -0.160 -0.181 False
VXX    7 10                  cheap IV/RV20    raw  -1.32  11  -2.13  20  -1.76   31 -0.649 -0.345 +0.158 -0.287 -0.328 False
VXX   30  5                    rich IV/HAR hedged  -1.01   6  -2.46  28  -1.77   34 -0.389 -0.243 -0.038 -0.207 -0.244 False
VXX    7 10               FOMC inside hold hedged  -1.94  24  -1.68  22  -1.79   46 -0.492 -0.238 +0.108 -0.202 -0.244 False
VXX   30 10                  cheap IV/RV20    raw  -1.24  11  -2.28  21  -1.80   32 -0.476 -0.271 +0.039 -0.235 -0.278 False
VXX   30 10                   rich IV/RV20    raw  -1.84  14  -1.74  11  -1.80   25 -0.527 -0.362 -0.124 -0.327 -0.364 False
VXX   30 10 front cheap IV7/IV30 bottom20% hedged  -1.62  15  -2.10  14  -1.81   29 -0.458 -0.270 +0.001 -0.230 -0.265 False
VXX    7  5                   cheap IV/HAR hedged  -1.21   8  -2.42  42  -1.84   50 -0.462 -0.229 +0.139 -0.184 -0.228 False
VXX    7  5                    rich IV/HAR    raw  -1.08   7  -2.74  29  -1.86   36 -0.596 -0.363 -0.039 -0.307 -0.363 False
VXX    7 10                   cheap IV/HAR    raw  -1.09   6  -2.64  20  -1.88   26 -0.657 -0.446 +0.060 -0.363 -0.412 False
VXX    7  5                   rich IV/RV20    raw  -1.68  23  -2.23  23  -1.93   46 -0.611 -0.370 +0.063 -0.293 -0.349 False
VXX    7  5                    VIX 5d jump    raw  -1.71  20  -2.18  24  -1.95   44 -0.567 -0.329 +0.023 -0.283 -0.333 False
VXX   30  5               FOMC inside hold hedged  -1.66  24  -2.42  21  -1.97   45 -0.360 -0.159 +0.040 -0.158 -0.179 False
VXX   30 10                   cheap IV/HAR    raw  -1.06   5  -2.64  22  -1.98   27 -0.475 -0.316 +0.026 -0.272 -0.308 False
VXX   30 10                   cheap IV/HAR hedged  -1.25   5  -2.64  22  -1.99   27 -0.422 -0.202 -0.019 -0.210 -0.231 False
VXX    7 10 front cheap IV7/IV30 bottom20%    raw  -2.08  15  -1.99  15  -2.00   30 -0.664 -0.402 -0.024 -0.361 -0.410 False
VXX   30  5                  cheap IV/RV20 hedged  -0.51  22  -3.02  45  -2.02   67 -0.417 -0.182 +0.045 -0.181 -0.210 False
VXX    7  5 front cheap IV7/IV30 bottom20% hedged  -1.63  35  -2.35  34  -2.03   69 -0.471 -0.261 +0.117 -0.199 -0.254 False
VXX   30  5                    VIX 5d jump hedged  -2.32  20  -2.25  25  -2.05   45 -0.394 -0.205 -0.029 -0.202 -0.232 False
VXX   30  5                    rich IV/HAR    raw  -0.97   6  -2.88  28  -2.08   34 -0.439 -0.290 -0.113 -0.264 -0.297 False
VXX   30 10 front cheap IV7/IV30 bottom20%    raw  -2.11  15  -2.08  14  -2.08   29 -0.501 -0.333 -0.062 -0.293 -0.329 False
VXX   30  5               FOMC inside hold    raw  -1.66  24  -2.48  21  -2.10   45 -0.392 -0.206 +0.037 -0.186 -0.219 False
VXX   30  5                   rich IV/RV20 hedged  -1.93  29  -2.24  22  -2.13   51 -0.408 -0.214 -0.025 -0.193 -0.223 False
VXX   30  5                  cheap IV/RV20    raw  -1.14  22  -3.13  45  -2.28   67 -0.431 -0.214 +0.022 -0.192 -0.230 False
VXX    7 10               FOMC inside hold    raw  -2.15  24  -2.49  22  -2.28   46 -0.685 -0.438 +0.082 -0.365 -0.411 False
VXX   30 10               FOMC inside hold hedged  -2.10  24  -2.44  20  -2.31   44 -0.410 -0.198 +0.030 -0.195 -0.217 False
VXX   30  5                   rich IV/RV20    raw  -2.33  29  -2.35  22  -2.40   51 -0.428 -0.241 -0.025 -0.222 -0.250 False
VXX   30 10               FOMC inside hold    raw  -2.02  24  -2.75  20  -2.42   44 -0.496 -0.313 -0.008 -0.278 -0.311 False
VXX   30  1              VIX backwardation    raw  -1.89  17  -3.15  58  -2.43   75 -0.369 -0.195 +0.060 -0.181 -0.211 False
VXX    7  5 front cheap IV7/IV30 bottom20%    raw  -2.42  35  -2.41  34  -2.48   69 -0.572 -0.314 +0.050 -0.265 -0.315 False
VXX   30  5                    VIX 5d jump    raw  -2.55  20  -2.30  25  -2.53   45 -0.440 -0.254 -0.077 -0.239 -0.274 False
VXX   30  5 front cheap IV7/IV30 bottom20% hedged  -2.09  36  -3.09  34  -2.61   70 -0.404 -0.207 -0.002 -0.195 -0.222 False
VXX   30  1              VIX backwardation hedged  -2.00  17  -3.50  58  -2.68   75 -0.361 -0.180 +0.011 -0.181 -0.204 False
VXX    7 10                  cheap IV rank hedged  -2.19  39  -3.23  43  -2.72   82 -0.508 -0.255 +0.089 -0.215 -0.259 False
VXX   30  5                   cheap IV/HAR hedged  -1.30  14  -3.92  55  -2.72   69 -0.429 -0.187 +0.006 -0.203 -0.223 False
VXX    7  5                  cheap IV rank hedged  -1.71  76  -4.03  99  -2.73  175 -0.478 -0.219 +0.159 -0.173 -0.223 False
VXX   30  5                   cheap IV/HAR    raw  -1.18  14  -3.79  55  -2.74   69 -0.462 -0.219 +0.008 -0.215 -0.242 False
VXX   30  5 front cheap IV7/IV30 bottom20%    raw  -2.48  36  -3.05  34  -2.86   70 -0.427 -0.221 -0.042 -0.215 -0.241 False
VXX   30 10                  cheap IV rank hedged  -2.63  39  -3.44  35  -2.91   74 -0.411 -0.197 +0.007 -0.192 -0.221 False
VXX    7  1                   rich IV/RV20    raw  -2.31 138  -4.07 124  -3.11  262 -0.325 -0.168 +0.034 -0.130 -0.173 False
VXX    7  1                   cheap IV/HAR    raw  -2.37  52  -4.00 215  -3.17  267 -0.305 -0.156 +0.080 -0.115 -0.152 False
VXX   30  1           shock day |r| top10%    raw  -2.54  45  -3.99  79  -3.18  124 -0.396 -0.182 +0.002 -0.185 -0.215 False
VXX    7  1                   rich IV/RV20 hedged  -2.56 138  -4.11 124  -3.29  262 -0.324 -0.163 +0.048 -0.129 -0.168 False
VXX   30 10                  cheap IV rank    raw  -2.92  39  -3.71  35  -3.33   74 -0.477 -0.301 +0.005 -0.256 -0.291 False
VXX    7  1                  cheap IV/RV20    raw  -2.07 147  -4.29 229  -3.34  376 -0.296 -0.127 +0.101 -0.098 -0.134 False
VXX    7  1                  cheap IV/RV20 hedged  -1.97 147  -4.35 229  -3.34  376 -0.294 -0.122 +0.084 -0.095 -0.129 False
VXX   30  1           shock day |r| top10% hedged  -2.68  45  -4.23  79  -3.34  124 -0.368 -0.164 +0.002 -0.181 -0.203 False
VXX    7  1                   cheap IV/HAR hedged  -2.34  52  -4.32 215  -3.36  267 -0.295 -0.150 +0.050 -0.118 -0.153 False
VXX    7  5                  cheap IV rank    raw  -2.54  76  -4.44  99  -3.37  175 -0.567 -0.304 +0.182 -0.219 -0.283 False
VXX    7  1                    rich IV/HAR    raw  -1.26  30  -4.72 170  -3.39  200 -0.356 -0.205 +0.067 -0.155 -0.194 False
VXX    7 10                  cheap IV rank    raw  -3.06  39  -4.17  43  -3.41   82 -0.663 -0.410 +0.069 -0.344 -0.390 False
VXX    7  1 front cheap IV7/IV30 bottom20%    raw  -3.38 181  -3.49 166  -3.43  347 -0.309 -0.161 +0.075 -0.120 -0.161 False
VXX    7  1                    VIX 5d jump    raw  -2.89 121  -3.97 139  -3.46  260 -0.342 -0.160 +0.072 -0.128 -0.165 False
VXX    7  1                    VIX 5d jump hedged  -2.81 121  -4.12 139  -3.50  260 -0.320 -0.155 +0.078 -0.123 -0.156 False
VXX    7  1                    rich IV/HAR hedged  -1.25  30  -4.95 170  -3.53  200 -0.350 -0.191 +0.057 -0.152 -0.187 False
VXX    7 10                            all hedged  -3.55  68  -3.71  64  -3.60  132 -0.515 -0.259 +0.087 -0.219 -0.265 False
VXX    7  1 front cheap IV7/IV30 bottom20% hedged  -3.49 181  -3.95 166  -3.71  347 -0.305 -0.152 +0.061 -0.122 -0.158 False
VXX   30  5                  cheap IV rank    raw  -3.42  81  -5.01  87  -3.90  168 -0.398 -0.197 +0.008 -0.184 -0.214 False
VXX    7  5                            all hedged  -3.27 145  -4.47 142  -3.99  287 -0.470 -0.220 +0.134 -0.179 -0.227 False
VXX   30  5                  cheap IV rank hedged  -3.15  81  -4.99  87  -4.01  168 -0.383 -0.170 +0.018 -0.171 -0.194 False
VXX   30  1                    rich IV/HAR    raw  -2.17  22  -6.35 160  -4.56  182 -0.372 -0.208 -0.045 -0.199 -0.222 False
VXX   30 10                            all hedged  -4.00  71  -5.20  66  -4.68  137 -0.427 -0.213 +0.002 -0.202 -0.232 False
VXX    7  5                            all    raw  -4.13 145  -5.26 142  -4.69  287 -0.565 -0.311 +0.174 -0.230 -0.291 False
VXX   30  1                    rich IV/HAR hedged  -2.22  22  -6.70 160  -4.79  182 -0.358 -0.200 -0.060 -0.198 -0.216 False
VXX   30  1                   rich IV/RV20    raw  -4.29 141  -5.54 111  -4.94  252 -0.337 -0.132 -0.016 -0.153 -0.170 False
VXX   30  1                    VIX 5d jump    raw  -4.44 121  -5.93 139  -5.03  260 -0.377 -0.144 -0.014 -0.171 -0.192 False
VXX    7 10                            all    raw  -4.35  68  -6.05  64  -5.07  132 -0.668 -0.409 +0.064 -0.345 -0.391 False
VXX   30  1                   rich IV/RV20 hedged  -4.58 141  -5.62 111  -5.10  252 -0.345 -0.128 -0.025 -0.154 -0.168 False
VXX   30  1                    VIX 5d jump hedged  -4.60 121  -6.16 139  -5.19  260 -0.359 -0.131 -0.025 -0.167 -0.183 False
VXX   30  1                  cheap IV/RV20    raw  -2.72 117  -7.76 233  -5.53  350 -0.441 -0.168 -0.013 -0.191 -0.216 False
VXX   30 10                            all    raw  -4.82  71  -6.98  66  -5.66  137 -0.490 -0.302 +0.002 -0.263 -0.299 False
VXX   30  1                  cheap IV/RV20 hedged  -2.78 117  -8.00 233  -5.67  350 -0.437 -0.169 -0.001 -0.191 -0.212 False
VXX    7  1                  cheap IV rank    raw  -4.66 450  -6.68 496  -5.70  946 -0.282 -0.134 +0.085 -0.102 -0.138 False
VXX   30  1 front cheap IV7/IV30 bottom20%    raw  -4.98 181  -6.56 166  -5.73  347 -0.351 -0.119 -0.021 -0.158 -0.173 False
VXX   30  1 front cheap IV7/IV30 bottom20% hedged  -5.25 181  -6.63 166  -5.84  347 -0.351 -0.118 -0.026 -0.159 -0.172 False
VXX    7  1                  cheap IV rank hedged  -4.97 450  -7.06 496  -6.05  946 -0.282 -0.128 +0.068 -0.103 -0.137 False
VXX   30  1                   cheap IV/HAR    raw  -3.70  78  -8.80 278  -6.28  356 -0.435 -0.189 -0.037 -0.215 -0.231 False
VXX   30  1                   cheap IV/HAR hedged  -3.66  78  -8.90 278  -6.31  356 -0.435 -0.184 -0.039 -0.215 -0.229 False
VXX   30  5                            all hedged  -5.08 146  -8.11 141  -6.43  287 -0.383 -0.174 +0.013 -0.173 -0.197 False
VXX   30  5                            all    raw  -5.64 146  -9.00 141  -6.76  287 -0.413 -0.205 -0.005 -0.195 -0.224 False
VXX    7  1                            all    raw  -6.46 741  -9.19 742  -7.84 1483 -0.297 -0.139 +0.074 -0.109 -0.145 False
VXX    7  1                            all hedged  -6.86 741  -9.73 742  -8.31 1483 -0.289 -0.133 +0.067 -0.108 -0.142 False
VXX   30  1                  cheap IV rank    raw  -7.94 409 -11.73 434  -9.44  843 -0.365 -0.110 -0.016 -0.157 -0.173 False
VXX   30  1                  cheap IV rank hedged  -8.35 409 -11.97 434  -9.65  843 -0.362 -0.110 -0.018 -0.158 -0.173 False
VXX   30  1                            all    raw -11.92 741 -21.03 742 -14.86 1483 -0.356 -0.114 -0.015 -0.153 -0.169 False
VXX   30  1                            all hedged -12.89 741 -21.98 742 -15.38 1483 -0.352 -0.107 -0.017 -0.152 -0.166 False
VXX    7  1              corr break < -0.3    raw    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
VXX    7  1              corr break < -0.3 hedged    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
VXX    7  5              corr break < -0.3    raw    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
VXX    7  5              corr break < -0.3 hedged    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
VXX    7 10              corr break < -0.3    raw    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
VXX    7 10              corr break < -0.3 hedged    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
VXX   30  1              corr break < -0.3    raw    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
VXX   30  1              corr break < -0.3 hedged    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
VXX   30  5              corr break < -0.3    raw    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
VXX   30  5              corr break < -0.3 hedged    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
VXX   30 10              corr break < -0.3    raw    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
VXX   30 10              corr break < -0.3 hedged    NaN   0    NaN   0    NaN    0    NaN    NaN    NaN    NaN    NaN False
```
