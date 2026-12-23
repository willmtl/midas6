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
SPY 15:50 NBBO, 1751 sessions; Sharpe annualized on h-session blocks (cash when off); pass (Sharpe >= 3 both halves): 0 of 180
 tk  dte  h                         signal    leg    sh1  n1    sh2  n2     sh    n    q10    q50    q90   mean   trim  pass
SPY    7  1              corr break < -0.3    raw   0.58   1    NaN   0   0.41    1 +0.127 +0.127 +0.127 +0.127    NaN False
SPY    7  1              corr break < -0.3 hedged   0.58   1    NaN   0   0.41    1 +0.058 +0.058 +0.058 +0.058    NaN False
SPY    7  5              corr break < -0.3 hedged   0.58   0    NaN   0   0.41    0 +0.162 +0.162 +0.162 +0.162    NaN False
SPY   30  5              corr break < -0.3 hedged   0.58   0    NaN   0   0.41    0 +0.062 +0.062 +0.062 +0.062    NaN False
SPY   30 10              corr break < -0.3 hedged   0.58   0    NaN   0   0.41    0 +0.248 +0.248 +0.248 +0.248    NaN False
SPY    7  1      cheap IV/HAR + |r| top20%    raw  -1.08   4   0.29  21   0.14   25 -0.197 -0.095 +0.243 +0.031 -0.086 False
SPY    7  1      cheap IV/HAR + |r| top20% hedged  -1.08   4   0.27  21   0.13   25 -0.189 -0.095 +0.247 +0.026 -0.087 False
SPY    7 10                    rich IV/HAR hedged  -0.56   2   0.29  19   0.07   21 -0.299 -0.050 +0.535 +0.033 -0.042 False
SPY    7  5                    rich IV/HAR hedged  -0.89   5   0.28  29  -0.01   34 -0.388 -0.089 +0.502 -0.003 -0.083 False
SPY   30 10                    rich IV/HAR hedged  -0.74   1  -0.02  18  -0.08   19 -0.212 -0.060 +0.281 -0.005 -0.059 False
SPY    7 10                    rich IV/HAR    raw  -0.43   2  -0.07  19  -0.09   21 -0.572 -0.094 +0.629 +0.006 -0.083 False
SPY   30  5                    rich IV/HAR    raw  -0.44   4  -0.17  31  -0.12   35 -0.185 -0.080 +0.185 -0.024 -0.065 False
SPY   30  5                    rich IV/HAR hedged  -0.86   4  -0.13  31  -0.14   35 -0.155 -0.042 +0.099 -0.011 -0.046 False
SPY    7 10 front cheap + FOMC inside hold hedged  -0.01   2  -0.58   0  -0.18    2 -0.409 -0.122 +0.236 -0.084 -0.112 False
SPY    7  5                    rich IV/HAR    raw  -0.40   5  -0.09  29  -0.19   34 -0.580 -0.181 +0.645 -0.037 -0.135 False
SPY    7  5              VIX backwardation hedged  -0.62   5  -0.13  11  -0.19   16 -0.354 -0.092 +0.257 -0.037 -0.109 False
SPY   30  5              VIX backwardation hedged  -0.47   5  -0.08  12  -0.20   17 -0.241 -0.056 +0.124 -0.021 -0.067 False
SPY   30 10                  cheap IV/RV20    raw  -0.33  13  -0.17  14  -0.20   27 -0.392 -0.171 +0.421 -0.038 -0.106 False
SPY   30 10                    rich IV/HAR    raw  -0.58   1  -0.20  18  -0.21   19 -0.320 -0.116 +0.323 -0.030 -0.087 False
SPY   30 10           FOMC 1 session ahead hedged  -0.58   1  -0.54   3  -0.23    4 -0.199 -0.054 +0.185 -0.037 -0.066 False
SPY   30  5           FOMC 1 session ahead    raw  -0.32   7  -0.13   6  -0.24   13 -0.193 -0.064 +0.225 -0.015 -0.045 False
SPY   30  5 front cheap + FOMC inside hold hedged  -0.34   0    NaN   0  -0.24    0 -0.089 -0.030 +0.098 -0.005 -0.057 False
SPY    7  5      cheap IV/HAR + |r| top20%    raw   0.00   1  -0.31   6  -0.25    7 -0.598 -0.185 +0.565 -0.046 -0.143 False
SPY    7 10                  cheap IV/RV20    raw  -0.45  11  -0.45  11  -0.28   22 -0.648 -0.249 +0.588 -0.089 -0.184 False
SPY   30 10 front cheap + FOMC inside hold hedged  -0.30   2  -0.42   0  -0.29    2 -0.233 -0.067 +0.152 -0.060 -0.074 False
SPY    7  1              VIX backwardation    raw  -0.95  17  -0.17  58  -0.30   75 -0.231 -0.075 +0.215 -0.018 -0.054 False
SPY    7 10           shock day |r| top10% hedged  -0.57   3  -0.52   3  -0.31    6 -0.365 -0.101 +0.381 -0.064 -0.118 False
SPY    7  5           FOMC 1 session ahead hedged  -0.81   5  -0.28   6  -0.31   11 -0.408 -0.152 +0.215 -0.065 -0.129 False
SPY    7  5                   rich IV/RV20 hedged  -0.91  23   0.03  35  -0.32   58 -0.388 -0.104 +0.306 -0.064 -0.118 False
SPY    7  5           FOMC 1 session ahead    raw  -0.52   5  -0.14   6  -0.33   11 -0.630 -0.242 +0.625 -0.104 -0.192 False
SPY    7  1              VIX backwardation hedged  -1.02  17  -0.20  58  -0.33   75 -0.233 -0.073 +0.220 -0.020 -0.057 False
SPY   30 10      cheap IV/HAR + |r| top20%    raw   0.58   0  -0.61   2  -0.33    2 -0.397 -0.182 +0.490 -0.065 -0.112 False
SPY    7  5 front cheap + FOMC inside hold hedged  -0.48   0    NaN   0  -0.34    0 -0.276 -0.072 +0.156 -0.063 -0.167 False
SPY   30  5      cheap IV/HAR + |r| top20%    raw  -0.58   1  -0.51   7  -0.34    8 -0.233 -0.090 +0.189 -0.050 -0.077 False
SPY   30 10           shock day |r| top10% hedged  -0.44   4  -0.55   3  -0.36    7 -0.281 -0.089 +0.259 -0.044 -0.089 False
SPY    7 10           shock day |r| top10%    raw  -0.86   3  -0.43   3  -0.36    6 -0.623 -0.343 +0.431 -0.193 -0.259 False
SPY    7 10                   rich IV/RV20 hedged  -0.37  10  -0.30  20  -0.37   30 -0.307 -0.099 +0.303 -0.048 -0.090 False
SPY    7  5      cheap IV/HAR + |r| top20% hedged  -0.00   1  -0.66   6  -0.38    7 -0.405 -0.128 +0.268 -0.076 -0.112 False
SPY   30  5      cheap IV/HAR + |r| top20% hedged  -0.58   1  -0.44   7  -0.38    8 -0.197 -0.056 +0.104 -0.037 -0.062 False
SPY   30  5 front cheap + FOMC inside hold    raw  -0.56   0    NaN   0  -0.40    0 -0.114 -0.040 +0.013 -0.047 -0.071 False
SPY   30 10              VIX backwardation hedged  -0.58   4  -0.64   6  -0.40   10 -0.261 -0.076 +0.152 -0.044 -0.089 False
SPY    7  5                    VIX 5d jump hedged  -0.63  23  -0.37  24  -0.40   47 -0.363 -0.136 +0.282 -0.063 -0.130 False
SPY    7 10              corr break < -0.3    raw  -0.58   0    NaN   0  -0.41    0 -0.605 -0.605 -0.605 -0.605    NaN False
SPY   30 10              corr break < -0.3    raw  -0.58   0    NaN   0  -0.41    0 -0.234 -0.234 -0.234 -0.234    NaN False
SPY    7 10              corr break < -0.3 hedged  -0.58   0    NaN   0  -0.41    0 -0.590 -0.590 -0.590 -0.590    NaN False
SPY   30  5              corr break < -0.3    raw  -0.58   0    NaN   0  -0.41    0 -0.087 -0.087 -0.087 -0.087    NaN False
SPY    7  5              corr break < -0.3    raw  -0.58   0    NaN   0  -0.41    0 -0.408 -0.408 -0.408 -0.408    NaN False
SPY   30  1              corr break < -0.3 hedged  -0.58   1    NaN   0  -0.41    1 -0.006 -0.006 -0.006 -0.006    NaN False
SPY    7  1 front cheap + FOMC inside hold    raw  -0.58   1    NaN   0  -0.41    1 -0.171 -0.171 -0.171 -0.171    NaN False
SPY    7  1 front cheap + FOMC inside hold hedged  -0.58   1    NaN   0  -0.41    1 -0.171 -0.171 -0.171 -0.171    NaN False
SPY   30  1 front cheap + FOMC inside hold hedged  -0.58   1    NaN   0  -0.41    1 -0.057 -0.057 -0.057 -0.057    NaN False
SPY   30  1 front cheap + FOMC inside hold    raw  -0.58   1    NaN   0  -0.41    1 -0.057 -0.057 -0.057 -0.057    NaN False
SPY   30  1              corr break < -0.3    raw  -0.58   1    NaN   0  -0.41    1 -0.000 -0.000 -0.000 -0.000    NaN False
SPY   30  1      cheap IV/HAR + |r| top20%    raw  -0.55   4  -0.55  29  -0.42   33 -0.114 -0.046 +0.029 -0.023 -0.049 False
SPY   30 10           FOMC 1 session ahead    raw  -0.58   1  -0.40   3  -0.42    4 -0.358 -0.173 +0.249 -0.098 -0.153 False
SPY   30 10      cheap IV/HAR + |r| top20% hedged   0.58   0  -0.73   2  -0.42    2 -0.273 -0.121 +0.151 -0.072 -0.106 False
SPY   30 10                   cheap IV/HAR hedged  -0.72   9  -0.51   8  -0.43   17 -0.206 -0.053 +0.133 -0.045 -0.065 False
SPY   30 10           shock day |r| top10%    raw  -0.81   4  -0.53   3  -0.44    7 -0.404 -0.211 +0.246 -0.128 -0.177 False
SPY   30  5                   cheap IV/HAR    raw  -0.11  17  -0.80  19  -0.44   36 -0.193 -0.068 +0.194 -0.028 -0.054 False
SPY   30  1      cheap IV/HAR + |r| top20% hedged  -0.56   4  -0.58  29  -0.44   33 -0.114 -0.046 +0.027 -0.024 -0.051 False
SPY   30 10                   cheap IV/HAR    raw   0.11   9  -1.29   8  -0.45   17 -0.367 -0.155 +0.348 -0.053 -0.094 False
SPY    7  5 front cheap + FOMC inside hold    raw  -0.63   0    NaN   0  -0.45    0 -0.416 -0.206 -0.033 -0.219 -0.297 False
SPY    7 10              VIX backwardation    raw  -0.58   4  -0.37   6  -0.45   10 -0.617 -0.237 +0.490 -0.146 -0.209 False
SPY    7 10              VIX backwardation hedged  -0.58   4  -0.72   6  -0.46   10 -0.317 -0.107 +0.145 -0.076 -0.141 False
SPY    7 10                    VIX 5d jump hedged  -0.78  10  -0.25  12  -0.46   22 -0.319 -0.146 +0.209 -0.063 -0.122 False
SPY   30 10              VIX backwardation    raw  -0.58   4  -0.49   6  -0.46   10 -0.385 -0.192 +0.308 -0.113 -0.153 False
SPY    7 10           FOMC 1 session ahead    raw  -0.58   1  -0.35   3  -0.46    4 -0.668 -0.385 +0.443 -0.212 -0.308 False
SPY    7 10                   cheap IV/HAR    raw   0.00  10  -1.02   9  -0.47   19 -0.579 -0.252 +0.489 -0.117 -0.181 False
SPY    7 10      cheap IV/HAR + |r| top20%    raw   0.12   0  -0.74   2  -0.49    2 -0.600 -0.297 +0.656 -0.118 -0.224 False
SPY    7 10           FOMC 1 session ahead hedged  -0.58   1  -0.54   3  -0.50    4 -0.365 -0.117 +0.160 -0.088 -0.139 False
SPY    7  1               FOMC inside hold hedged  -0.80  24  -0.18  24  -0.51   48 -0.249 -0.087 +0.135 -0.043 -0.093 False
SPY    7  1           FOMC 1 session ahead hedged  -0.80  24  -0.18  24  -0.51   48 -0.249 -0.087 +0.135 -0.043 -0.093 False
SPY   30  5               FOMC inside hold    raw  -0.57  24  -0.78  24  -0.52   48 -0.210 -0.074 +0.221 -0.029 -0.057 False
SPY    7  5               FOMC inside hold    raw  -0.42  21  -0.85  24  -0.52   45 -0.587 -0.262 +0.590 -0.096 -0.171 False
SPY    7 10      cheap IV/HAR + |r| top20% hedged   0.09   0  -0.78   2  -0.53    2 -0.351 -0.195 +0.117 -0.111 -0.167 False
SPY   30 10 front cheap + FOMC inside hold    raw  -0.40   2  -0.59   0  -0.53    2 -0.341 -0.234 +0.170 -0.139 -0.164 False
SPY   30  5                   cheap IV/HAR hedged  -0.61  17  -0.60  19  -0.55   36 -0.157 -0.031 +0.140 -0.024 -0.039 False
SPY   30  5           FOMC 1 session ahead hedged  -0.58   7  -0.46   6  -0.55   13 -0.149 -0.041 +0.127 -0.018 -0.037 False
SPY   30 10               FOMC inside hold    raw  -0.22  24  -1.04  24  -0.55   48 -0.365 -0.153 +0.310 -0.065 -0.112 False
SPY    7  1               FOMC inside hold    raw  -0.86  24  -0.22  24  -0.56   48 -0.246 -0.094 +0.136 -0.046 -0.095 False
SPY    7  1           FOMC 1 session ahead    raw  -0.86  24  -0.22  24  -0.56   48 -0.246 -0.094 +0.136 -0.046 -0.095 False
SPY    7  5           shock day |r| top10% hedged  -0.42   8  -0.22  10  -0.57   18 -0.419 -0.130 +0.290 -0.053 -0.131 False
SPY    7  5              VIX backwardation    raw  -0.94   5  -0.64  11  -0.57   16 -0.562 -0.142 +0.406 -0.091 -0.161 False
SPY    7 10 front cheap + FOMC inside hold    raw  -0.44   2  -0.59   0  -0.58    2 -0.648 -0.389 +0.389 -0.266 -0.312 False
SPY    7 10                   cheap IV/HAR hedged  -0.85  10  -0.52   9  -0.61   19 -0.333 -0.078 +0.176 -0.071 -0.106 False
SPY    7  5           shock day |r| top10%    raw  -1.26   8  -0.19  10  -0.63   18 -0.587 -0.288 +0.377 -0.148 -0.219 False
SPY   30 10                  cheap IV/RV20 hedged  -0.98  13  -0.35  14  -0.66   27 -0.268 -0.092 +0.104 -0.069 -0.106 False
SPY    7  5                  cheap IV/RV20    raw  -1.16  25  -0.47  25  -0.72   50 -0.596 -0.250 +0.494 -0.119 -0.183 False
SPY    7  5                    VIX 5d jump    raw  -0.72  23  -0.43  24  -0.73   47 -0.580 -0.245 +0.507 -0.133 -0.208 False
SPY   30 10                   rich IV/RV20 hedged  -0.77   8  -0.63  22  -0.75   30 -0.231 -0.083 +0.149 -0.055 -0.080 False
SPY   30 10                    VIX 5d jump hedged  -1.09  10  -0.32  12  -0.76   22 -0.262 -0.114 +0.151 -0.057 -0.095 False
SPY    7  5               FOMC inside hold hedged  -0.78  21  -0.74  24  -0.76   45 -0.397 -0.142 +0.233 -0.082 -0.128 False
SPY    7 10                    VIX 5d jump    raw  -1.26  10  -0.39  12  -0.78   22 -0.627 -0.227 +0.430 -0.167 -0.228 False
SPY   30  5               FOMC inside hold hedged  -0.86  24  -0.46  24  -0.80   48 -0.159 -0.043 +0.102 -0.032 -0.049 False
SPY    7 10               FOMC inside hold hedged  -1.15  22  -0.66  24  -0.80   46 -0.330 -0.120 +0.222 -0.072 -0.111 False
SPY   30  5                    VIX 5d jump hedged  -1.75  23  -0.46  25  -0.80   48 -0.194 -0.082 +0.084 -0.053 -0.085 False
SPY    7 10               FOMC inside hold    raw  -0.60  22  -0.93  24  -0.82   46 -0.641 -0.253 +0.490 -0.137 -0.204 False
SPY    7 10                   rich IV/RV20    raw  -0.99  10  -0.64  20  -0.84   30 -0.610 -0.223 +0.452 -0.164 -0.220 False
SPY    7  1                    rich IV/HAR    raw  -1.15  20  -1.02 155  -0.84  175 -0.190 -0.066 +0.131 -0.027 -0.057 False
SPY   30  5              VIX backwardation    raw  -0.86   5  -0.81  12  -0.84   17 -0.243 -0.093 +0.155 -0.059 -0.091 False
SPY   30 10                    VIX 5d jump    raw  -1.34  10  -0.54  12  -0.87   22 -0.383 -0.184 +0.250 -0.118 -0.156 False
SPY   30 10               FOMC inside hold hedged  -1.03  24  -0.69  24  -0.87   48 -0.219 -0.060 +0.151 -0.045 -0.068 False
SPY    7  1                    rich IV/HAR hedged  -1.19  20  -1.04 155  -0.87  175 -0.194 -0.066 +0.135 -0.028 -0.059 False
SPY    7  5                   cheap IV/HAR hedged  -0.65  17  -1.12  25  -0.87   42 -0.431 -0.129 +0.284 -0.093 -0.131 False
SPY   30  5           shock day |r| top10%    raw  -1.36   9  -0.66  10  -0.88   19 -0.269 -0.127 +0.145 -0.073 -0.112 False
SPY    7 10 front cheap IV7/IV30 bottom20% hedged  -0.53  14  -1.03  15  -0.88   29 -0.420 -0.147 +0.254 -0.106 -0.140 False
SPY    7 10                  cheap IV/RV20 hedged  -1.04  11  -1.16  11  -0.89   22 -0.380 -0.142 +0.155 -0.093 -0.146 False
SPY    7  1                   cheap IV/HAR    raw  -0.97 102  -0.91 139  -0.90  241 -0.175 -0.080 +0.172 -0.029 -0.064 False
SPY   30  5           shock day |r| top10% hedged  -0.82   9  -0.70  10  -0.92   19 -0.221 -0.081 +0.100 -0.044 -0.088 False
SPY    7  5 front cheap IV7/IV30 bottom20% hedged  -1.10  25  -1.11  28  -0.93   53 -0.478 -0.202 +0.372 -0.123 -0.171 False
SPY    7  1                   cheap IV/HAR hedged  -0.97 102  -0.95 139  -0.93  241 -0.176 -0.080 +0.141 -0.030 -0.065 False
SPY   30  5                  cheap IV/RV20    raw  -1.37  25  -0.45  32  -0.95   57 -0.223 -0.087 +0.165 -0.052 -0.083 False
SPY    7  5                  cheap IV/RV20 hedged  -1.06  25  -1.03  25  -0.97   50 -0.448 -0.154 +0.293 -0.110 -0.150 False
SPY   30 10 front cheap IV7/IV30 bottom20% hedged  -0.66  14  -1.18  15  -0.97   29 -0.269 -0.096 +0.138 -0.076 -0.096 False
SPY   30  5                    VIX 5d jump    raw  -1.99  23  -0.58  25  -0.98   48 -0.236 -0.108 +0.102 -0.076 -0.109 False
SPY   30  1               FOMC inside hold    raw  -1.14  24  -0.95  24  -1.04   48 -0.106 -0.041 +0.044 -0.033 -0.048 False
SPY   30  1           FOMC 1 session ahead    raw  -1.14  24  -0.95  24  -1.04   48 -0.106 -0.041 +0.044 -0.033 -0.048 False
SPY   30  1               FOMC inside hold hedged  -1.18  24  -0.88  24  -1.04   48 -0.111 -0.042 +0.045 -0.033 -0.048 False
SPY   30  1           FOMC 1 session ahead hedged  -1.18  24  -0.88  24  -1.04   48 -0.111 -0.042 +0.045 -0.033 -0.048 False
SPY    7  5                   cheap IV/HAR    raw  -0.54  17  -1.22  25  -1.05   42 -0.602 -0.282 +0.460 -0.158 -0.220 False
SPY   30 10                   rich IV/RV20    raw  -1.09   8  -1.03  22  -1.09   30 -0.317 -0.166 +0.208 -0.113 -0.148 False
SPY   30  1              VIX backwardation hedged  -1.58  17  -1.11  58  -1.10   75 -0.135 -0.044 +0.085 -0.033 -0.050 False
SPY   30  1              VIX backwardation    raw  -1.56  17  -1.13  58  -1.12   75 -0.131 -0.046 +0.077 -0.032 -0.048 False
SPY   30 10                            all    raw  -1.49  75  -1.23  74  -1.14  149 -0.353 -0.163 +0.297 -0.081 -0.127 False
SPY    7  1           shock day |r| top10% hedged  -1.62  44  -0.77  39  -1.20   83 -0.231 -0.121 +0.138 -0.070 -0.110 False
SPY    7  1           shock day |r| top10%    raw  -1.62  44  -0.78  39  -1.21   83 -0.230 -0.120 +0.159 -0.069 -0.108 False
SPY   30 10 front cheap IV7/IV30 bottom20%    raw  -0.99  14  -1.39  15  -1.22   29 -0.333 -0.201 +0.160 -0.141 -0.176 False
SPY    7 10 front cheap IV7/IV30 bottom20%    raw  -0.95  14  -1.39  15  -1.23   29 -0.611 -0.382 +0.312 -0.254 -0.319 False
SPY    7  5                   rich IV/RV20    raw  -1.51  23  -1.05  35  -1.25   58 -0.595 -0.275 +0.450 -0.162 -0.220 False
SPY   30  5                   rich IV/RV20 hedged  -1.14  17  -1.69  40  -1.26   57 -0.154 -0.052 +0.079 -0.044 -0.060 False
SPY    7  1 front cheap IV7/IV30 bottom20%    raw  -1.41 122  -1.17 137  -1.28  259 -0.192 -0.085 +0.137 -0.040 -0.075 False
SPY    7  1 front cheap IV7/IV30 bottom20% hedged  -1.52 122  -1.15 137  -1.32  259 -0.194 -0.080 +0.132 -0.041 -0.076 False
SPY   30  5                  cheap IV/RV20 hedged  -1.91  25  -0.89  32  -1.34   57 -0.199 -0.069 +0.080 -0.061 -0.077 False
SPY    7 10                            all hedged  -2.06  72  -0.87  74  -1.35  146 -0.363 -0.126 +0.200 -0.082 -0.125 False
SPY   30  5 front cheap IV7/IV30 bottom20% hedged  -1.20  25  -1.64  28  -1.39   53 -0.183 -0.079 +0.072 -0.063 -0.078 False
SPY    7 10                            all    raw  -1.82  72  -1.32  74  -1.50  146 -0.618 -0.263 +0.482 -0.145 -0.213 False
SPY   30  5                   rich IV/RV20    raw  -1.65  17  -1.64  40  -1.52   57 -0.197 -0.096 +0.084 -0.070 -0.091 False
SPY    7  1                   rich IV/RV20    raw  -1.85 125  -1.24 169  -1.53  294 -0.192 -0.075 +0.119 -0.040 -0.070 False
SPY   30 10                            all hedged  -2.49  75  -1.01  74  -1.53  149 -0.248 -0.081 +0.136 -0.058 -0.086 False
SPY    7  1                   rich IV/RV20 hedged  -1.87 125  -1.28 169  -1.56  294 -0.196 -0.077 +0.120 -0.041 -0.071 False
SPY   30  1                   cheap IV/HAR    raw  -1.54  94  -1.66 115  -1.56  209 -0.077 -0.027 +0.036 -0.019 -0.030 False
SPY   30  1                   cheap IV/HAR hedged  -1.59  94  -1.68 115  -1.59  209 -0.077 -0.027 +0.033 -0.019 -0.030 False
SPY    7  5 front cheap IV7/IV30 bottom20%    raw  -1.68  25  -1.57  28  -1.61   53 -0.593 -0.354 +0.371 -0.217 -0.278 False
SPY    7 10                  cheap IV rank hedged  -1.71  36  -1.64  43  -1.67   79 -0.400 -0.155 +0.195 -0.114 -0.147 False
SPY    7 10                  cheap IV rank    raw  -1.08  36  -2.23  43  -1.68   79 -0.619 -0.330 +0.433 -0.203 -0.263 False
SPY    7  1                  cheap IV/RV20    raw  -1.56 122  -1.81 146  -1.69  268 -0.196 -0.085 +0.136 -0.044 -0.073 False
SPY    7  5                            all    raw  -1.61 147  -1.51 147  -1.70  294 -0.596 -0.264 +0.547 -0.121 -0.193 False
SPY    7  5                            all hedged  -2.33 147  -1.65 147  -1.74  294 -0.415 -0.132 +0.286 -0.085 -0.133 False
SPY    7  5                  cheap IV rank    raw  -1.72  70  -1.88  71  -1.76  141 -0.601 -0.307 +0.473 -0.170 -0.234 False
SPY    7  5                  cheap IV rank hedged  -1.75  70  -1.76  71  -1.76  141 -0.445 -0.169 +0.299 -0.117 -0.162 False
SPY   30  1           shock day |r| top10% hedged  -2.35  44  -1.07  39  -1.78   83 -0.195 -0.054 +0.012 -0.058 -0.078 False
SPY   30 10                  cheap IV rank hedged  -2.00  36  -1.54  46  -1.78   82 -0.259 -0.089 +0.118 -0.075 -0.094 False
SPY    7  1                  cheap IV/RV20 hedged  -1.73 122  -1.85 146  -1.79  268 -0.196 -0.083 +0.142 -0.046 -0.074 False
SPY   30  1           shock day |r| top10%    raw  -2.38  44  -1.13  39  -1.83   83 -0.199 -0.054 +0.012 -0.059 -0.077 False
SPY   30 10                  cheap IV rank    raw  -1.34  36  -1.95  46  -1.83   82 -0.346 -0.180 +0.238 -0.115 -0.151 False
SPY   30  5 front cheap IV7/IV30 bottom20%    raw  -1.80  25  -2.23  28  -1.94   53 -0.195 -0.104 +0.054 -0.085 -0.100 False
SPY    7  1                    VIX 5d jump    raw  -2.14 123  -2.00 140  -2.06  263 -0.208 -0.089 +0.142 -0.053 -0.079 False
SPY    7  1                    VIX 5d jump hedged  -2.19 123  -1.99 140  -2.07  263 -0.210 -0.089 +0.137 -0.053 -0.080 False
SPY   30  5                            all    raw  -3.08 151  -1.74 148  -2.14  299 -0.203 -0.090 +0.135 -0.054 -0.081 False
SPY   30  1                    rich IV/HAR    raw  -1.48  21  -2.93 166  -2.24  187 -0.094 -0.032 +0.039 -0.027 -0.037 False
SPY   30  1                    rich IV/HAR hedged  -1.56  21  -2.91 166  -2.24  187 -0.095 -0.034 +0.046 -0.028 -0.038 False
SPY   30  5                  cheap IV rank    raw  -2.20  74  -2.49  92  -2.32  166 -0.196 -0.087 +0.113 -0.060 -0.081 False
SPY   30  5                  cheap IV rank hedged  -2.42  74  -2.12  92  -2.35  166 -0.172 -0.060 +0.089 -0.049 -0.063 False
SPY   30  5                            all hedged  -3.68 151  -1.73 148  -2.62  299 -0.178 -0.060 +0.090 -0.048 -0.066 False
SPY    7  1                  cheap IV rank hedged  -2.69 381  -2.79 391  -2.74  772 -0.190 -0.082 +0.135 -0.043 -0.073 False
SPY    7  1                  cheap IV rank    raw  -2.64 381  -2.85 391  -2.74  772 -0.190 -0.087 +0.141 -0.043 -0.073 False
SPY   30  1                   rich IV/RV20    raw  -2.46  95  -3.17 189  -2.82  284 -0.085 -0.030 +0.035 -0.027 -0.035 False
SPY   30  1                   rich IV/RV20 hedged  -2.45  95  -3.22 189  -2.83  284 -0.088 -0.031 +0.039 -0.027 -0.036 False
SPY   30  1 front cheap IV7/IV30 bottom20% hedged  -3.17 122  -3.15 137  -3.13  259 -0.074 -0.029 +0.019 -0.029 -0.036 False
SPY   30  1 front cheap IV7/IV30 bottom20%    raw  -3.19 122  -3.18 137  -3.16  259 -0.077 -0.029 +0.024 -0.029 -0.036 False
SPY   30  1                    VIX 5d jump hedged  -3.96 123  -2.84 140  -3.40  263 -0.128 -0.043 +0.025 -0.045 -0.056 False
SPY   30  1                    VIX 5d jump    raw  -3.96 123  -2.91 140  -3.44  263 -0.124 -0.044 +0.023 -0.044 -0.055 False
SPY    7  1                            all    raw  -3.85 752  -3.29 744  -3.56 1496 -0.192 -0.079 +0.147 -0.040 -0.069 False
SPY    7  1                            all hedged  -3.93 752  -3.36 744  -3.63 1496 -0.194 -0.078 +0.140 -0.041 -0.069 False
SPY   30  1                  cheap IV/RV20 hedged  -3.92 121  -3.47 149  -3.66  270 -0.147 -0.040 +0.029 -0.049 -0.059 False
SPY   30  1                  cheap IV/RV20    raw  -3.97 121  -3.48 149  -3.69  270 -0.140 -0.040 +0.029 -0.049 -0.058 False
SPY   30  1                  cheap IV rank    raw  -4.81 374  -4.86 455  -4.84  829 -0.078 -0.029 +0.034 -0.024 -0.032 False
SPY   30  1                  cheap IV rank hedged  -4.87 374  -4.90 455  -4.89  829 -0.078 -0.030 +0.033 -0.024 -0.032 False
SPY   30  1                            all    raw  -8.66 753  -6.95 744  -7.82 1497 -0.098 -0.032 +0.033 -0.033 -0.042 False
SPY   30  1                            all hedged  -8.67 753  -6.98 744  -7.84 1497 -0.099 -0.033 +0.033 -0.033 -0.042 False
```
