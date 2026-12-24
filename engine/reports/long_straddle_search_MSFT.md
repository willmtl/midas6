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
MSFT 15:50 NBBO, 1749 sessions; Sharpe annualized on h-session blocks (cash when off); pass (Sharpe >= 3 both halves): 0 of 168
  tk  dte  h                          signal    leg    sh1  n1    sh2  n2     sh    n    q10    q50    q90   mean   trim  pass
MSFT   30 10               corr break < -0.3    raw   0.03   4   0.29  10   0.15   14 -0.316 -0.098 +0.610 +0.053 -0.033 False
MSFT   30 10                     rich IV/HAR    raw   0.35   2   0.19  25   0.15   27 -0.405 -0.096 +0.694 +0.031 -0.049 False
MSFT   30 10                   cheap IV/RV20    raw   0.22  17  -0.14  17   0.10   34 -0.330 -0.102 +0.569 +0.013 -0.042 False
MSFT   30 10               corr break < -0.3 hedged  -0.45   4   0.27  10   0.04   14 -0.193 -0.050 +0.246 +0.007 -0.024 False
MSFT   30  5               corr break < -0.3    raw  -0.23  10   0.05  23   0.02   33 -0.198 -0.071 +0.272 +0.003 -0.054 False
MSFT   30 10       cheap IV/HAR + |r| top20% hedged  -0.75   2  -0.58   3  -0.00    5 -0.293 -0.072 +0.053 -0.094 -0.108 False
MSFT    7 10                   cheap IV/RV20    raw   0.31  16  -0.40  15  -0.03   31 -0.569 -0.169 +0.860 -0.013 -0.089 False
MSFT   30 10            earnings inside hold    raw  -0.39  12   0.10  12  -0.06   24 -0.453 -0.208 +0.767 -0.012 -0.090 False
MSFT    7  1            earnings inside hold    raw  -0.33  12   0.03  12  -0.09   24 -0.415 -0.159 +0.605 -0.018 -0.099 False
MSFT    7  1            earnings inside hold hedged  -0.40  12   0.05  12  -0.09   24 -0.408 -0.146 +0.557 -0.019 -0.099 False
MSFT   30 10                     rich IV/HAR hedged  -0.58   2  -0.13  25  -0.11   27 -0.277 -0.062 +0.330 -0.013 -0.051 False
MSFT   30  5       cheap IV/HAR + |r| top20% hedged  -0.15   3  -0.79   3  -0.11    6 -0.212 -0.064 +0.125 -0.057 -0.072 False
MSFT   30 10            earnings inside hold hedged  -0.66  12   0.17  12  -0.15   24 -0.307 -0.068 +0.348 -0.016 -0.051 False
MSFT   30  5            earnings inside hold    raw  -0.68  12   0.18  12  -0.15   24 -0.365 -0.164 +0.495 -0.023 -0.088 False
MSFT    7 10     1-3 sessions after earnings    raw   0.05   6  -0.68   3  -0.17    9 -0.565 -0.229 +0.424 -0.109 -0.185 False
MSFT    7  5     1-3 sessions after earnings hedged  -0.48   9  -0.48  10  -0.17   19 -0.401 -0.130 +0.339 -0.065 -0.117 False
MSFT    7 10               VIX backwardation    raw  -0.78   0  -0.15   6  -0.18    6 -0.612 -0.339 +0.402 -0.161 -0.267 False
MSFT   30  5                     rich IV/HAR    raw  -0.57   4  -0.14  51  -0.18   55 -0.269 -0.053 +0.210 -0.012 -0.064 False
MSFT   30 10               VIX backwardation    raw  -0.81   0  -0.04   6  -0.19    6 -0.373 -0.220 +0.452 -0.072 -0.145 False
MSFT    7 10     1-3 sessions after earnings hedged  -0.13   6  -0.78   3  -0.19    9 -0.364 -0.115 +0.397 -0.045 -0.092 False
MSFT    7  5       cheap IV/HAR + |r| top20%    raw  -0.34   3  -0.13   2  -0.20    5 -0.578 -0.224 +0.459 -0.087 -0.142 False
MSFT    7  5               corr break < -0.3    raw  -0.13  10  -0.89  22  -0.21   32 -0.529 -0.232 +0.548 -0.075 -0.145 False
MSFT    7  5                     rich IV/HAR    raw  -0.58   7  -0.47  41  -0.22   48 -0.584 -0.105 +0.563 -0.055 -0.126 False
MSFT   30  5            earnings inside hold hedged  -0.56  12   0.11  12  -0.23   24 -0.301 -0.061 +0.368 -0.019 -0.052 False
MSFT   30 10            shock day |r| top10% hedged  -0.68   3  -0.04   4  -0.24    7 -0.276 -0.081 +0.196 -0.037 -0.075 False
MSFT   30  1            earnings inside hold    raw  -0.78  12   0.03  12  -0.24   24 -0.289 -0.046 +0.399 -0.031 -0.080 False
MSFT    7 10                   cheap IV/RV20 hedged   0.07  16  -0.71  15  -0.26   31 -0.327 -0.063 +0.289 -0.037 -0.075 False
MSFT    7 10               corr break < -0.3 hedged   0.08   4  -0.42   9  -0.27   13 -0.317 -0.034 +0.270 -0.027 -0.066 False
MSFT    7 10 corr break, no earnings in hold hedged   0.08   4  -0.68   9  -0.27   13 -0.319 -0.045 +0.233 -0.046 -0.076 False
MSFT    7 10                     rich IV/HAR    raw   0.41   3  -0.47  19  -0.28   22 -0.638 -0.213 +0.702 -0.095 -0.180 False
MSFT    7 10            earnings inside hold hedged  -0.76  12  -0.31  11  -0.28   23 -0.447 -0.140 +0.428 -0.054 -0.111 False
MSFT    7 10            shock day |r| top10%    raw  -0.48   3   0.28   4  -0.28    7 -0.572 -0.213 +0.554 -0.083 -0.148 False
MSFT   30  5                    cheap IV/HAR hedged   0.05  16  -0.60  19  -0.28   35 -0.173 -0.048 +0.194 -0.015 -0.035 False
MSFT    7 10               corr break < -0.3    raw   0.12   4  -0.57   9  -0.28   13 -0.536 -0.239 +0.754 -0.058 -0.136 False
MSFT    7 10                     rich IV/HAR hedged  -0.48   3  -0.33  19  -0.29   22 -0.444 -0.135 +0.443 -0.045 -0.104 False
MSFT    7  5            shock day |r| top10% hedged  -0.70  10  -0.34   9  -0.30   19 -0.449 -0.094 +0.361 -0.065 -0.108 False
MSFT   30  1            earnings inside hold hedged  -0.90  12  -0.01  12  -0.30   24 -0.283 -0.041 +0.304 -0.037 -0.088 False
MSFT    7 10 corr break, no earnings in hold    raw   0.12   4  -0.57   9  -0.30   13 -0.541 -0.248 +0.737 -0.080 -0.148 False
MSFT   30  5               corr break < -0.3 hedged  -0.33  10  -0.18  23  -0.31   33 -0.188 -0.043 +0.137 -0.020 -0.050 False
MSFT    7  5            earnings inside hold hedged  -0.53  12  -0.29  11  -0.32   23 -0.524 -0.204 +0.544 -0.079 -0.135 False
MSFT    7  5                     rich IV/HAR hedged  -0.30   7  -0.37  41  -0.32   48 -0.437 -0.076 +0.368 -0.051 -0.098 False
MSFT   30 10               VIX backwardation hedged  -0.57   0  -0.45   6  -0.32    6 -0.298 -0.080 +0.167 -0.073 -0.104 False
MSFT    7 10            earnings inside hold    raw  -0.19  12  -0.56  11  -0.33   23 -0.660 -0.291 +0.881 -0.099 -0.179 False
MSFT    7  5 corr break, no earnings in hold    raw  -0.13  10  -0.89  22  -0.33   32 -0.532 -0.234 +0.541 -0.085 -0.151 False
MSFT   30 10 corr break, no earnings in hold    raw   0.03   4  -0.40   9  -0.34   13 -0.321 -0.121 +0.405 -0.039 -0.087 False
MSFT    7  5       cheap IV/HAR + |r| top20% hedged  -0.58   3  -0.10   2  -0.34    5 -0.495 -0.166 +0.380 -0.098 -0.142 False
MSFT   30 10                    cheap IV/HAR hedged  -0.05   8  -0.64  12  -0.34   20 -0.234 -0.071 +0.196 -0.035 -0.056 False
MSFT    7 10            shock day |r| top10% hedged  -0.25   3  -0.51   4  -0.35    7 -0.390 -0.070 +0.269 -0.060 -0.103 False
MSFT   30  5                     rich IV/HAR hedged  -0.51   4  -0.44  51  -0.37   55 -0.229 -0.043 +0.148 -0.023 -0.055 False
MSFT   30 10     1-3 sessions after earnings hedged  -0.20   6  -0.70   3  -0.38    9 -0.296 -0.089 +0.289 -0.054 -0.084 False
MSFT   30 10                   cheap IV/RV20 hedged  -0.09  17  -0.59  17  -0.39   34 -0.228 -0.039 +0.196 -0.023 -0.044 False
MSFT   30 10 corr break, no earnings in hold hedged  -0.45   4  -0.37   9  -0.39   13 -0.196 -0.060 +0.181 -0.035 -0.053 False
MSFT    7  5               corr break < -0.3 hedged   0.08  10  -0.87  22  -0.41   32 -0.395 -0.101 +0.371 -0.056 -0.101 False
MSFT    7  5 corr break, no earnings in hold hedged   0.08  10  -0.88  22  -0.41   32 -0.396 -0.101 +0.343 -0.062 -0.105 False
MSFT    7 10       cheap IV/HAR + |r| top20%    raw  -0.43   2  -0.58   2  -0.41    4 -0.599 -0.211 +0.515 -0.094 -0.153 False
MSFT    7 10       cheap IV/HAR + |r| top20% hedged  -0.58   2  -0.58   2  -0.41    4 -0.362 -0.172 +0.071 -0.165 -0.187 False
MSFT   30 10       cheap IV/HAR + |r| top20%    raw  -0.58   2  -0.58   3  -0.41    5 -0.356 -0.244 +0.274 -0.097 -0.125 False
MSFT    7 10                    cheap IV/HAR hedged  -0.36   8  -0.60   9  -0.41   17 -0.364 -0.118 +0.271 -0.069 -0.100 False
MSFT   30 10     1-3 sessions after earnings    raw  -0.10   6  -0.78   3  -0.41    9 -0.385 -0.186 +0.231 -0.103 -0.152 False
MSFT    7  5                   cheap IV/RV20    raw   0.03  26  -0.66  26  -0.44   52 -0.489 -0.225 +0.515 -0.057 -0.130 False
MSFT    7  5                    rich IV/RV20 hedged  -0.89  19  -0.48  36  -0.44   55 -0.440 -0.073 +0.290 -0.054 -0.106 False
MSFT    7  1     1-3 sessions after earnings    raw  -0.95  36  -0.13  36  -0.44   72 -0.214 -0.099 +0.192 -0.027 -0.065 False
MSFT   30  5                   cheap IV/RV20    raw  -0.70  33  -0.56  30  -0.46   63 -0.212 -0.082 +0.229 -0.034 -0.065 False
MSFT   30 10            shock day |r| top10%    raw  -0.71   3  -0.16   4  -0.46    7 -0.375 -0.149 +0.412 -0.060 -0.112 False
MSFT   30  5                    cheap IV/HAR    raw  -0.28  16  -0.51  19  -0.47   35 -0.207 -0.064 +0.191 -0.028 -0.057 False
MSFT   30  5       cheap IV/HAR + |r| top20%    raw  -0.14   3  -0.67   3  -0.47    6 -0.226 -0.086 +0.127 -0.042 -0.068 False
MSFT   30 10                    cheap IV/HAR    raw  -0.41   8  -0.60  12  -0.50   20 -0.335 -0.178 +0.394 -0.079 -0.124 False
MSFT    7  5            shock day |r| top10%    raw  -0.82  10  -0.38   9  -0.51   19 -0.627 -0.240 +0.639 -0.099 -0.171 False
MSFT   30 10                    rich IV/RV20    raw  -1.08  14  -0.36  24  -0.51   38 -0.416 -0.134 +0.323 -0.075 -0.127 False
MSFT   30  5 corr break, no earnings in hold    raw  -0.23  10  -0.81  22  -0.52   32 -0.200 -0.076 +0.192 -0.040 -0.068 False
MSFT    7 10               VIX backwardation hedged   0.16   0  -0.70   6  -0.52    6 -0.389 -0.114 +0.219 -0.102 -0.132 False
MSFT    7  5            earnings inside hold    raw  -0.69  12  -0.45  11  -0.53   23 -0.640 -0.324 +0.783 -0.126 -0.197 False
MSFT   30  5     1-3 sessions after earnings hedged  -0.95   9  -0.21  10  -0.53   19 -0.216 -0.091 +0.139 -0.068 -0.093 False
MSFT   30 10                    rich IV/RV20 hedged  -1.11  14  -0.28  24  -0.54   38 -0.279 -0.065 +0.154 -0.053 -0.084 False
MSFT    7  5                    cheap IV/HAR hedged  -0.46  21  -0.50  19  -0.54   40 -0.389 -0.124 +0.357 -0.064 -0.106 False
MSFT    7 10                    rich IV/RV20 hedged  -0.69  10  -0.49  23  -0.55   33 -0.412 -0.128 +0.306 -0.075 -0.127 False
MSFT    7  1     1-3 sessions after earnings hedged  -1.38  36  -0.13  36  -0.57   72 -0.207 -0.099 +0.170 -0.035 -0.073 False
MSFT    7  5                   cheap IV/RV20 hedged  -0.12  26  -1.19  26  -0.60   52 -0.442 -0.131 +0.387 -0.067 -0.112 False
MSFT   30  5            shock day |r| top10% hedged  -1.09  10  -0.45   9  -0.62   19 -0.232 -0.084 +0.153 -0.053 -0.077 False
MSFT    7 10                    cheap IV/HAR    raw  -0.72   8  -0.92   9  -0.65   17 -0.583 -0.291 +0.486 -0.162 -0.229 False
MSFT    7  1       cheap IV/HAR + |r| top20% hedged  -1.03   7  -0.56  15  -0.66   22 -0.183 -0.101 +0.053 -0.059 -0.100 False
MSFT    7  5               VIX backwardation    raw  -0.74   0  -0.65  13  -0.67   13 -0.599 -0.180 +0.274 -0.162 -0.213 False
MSFT   30  5                    rich IV/RV20    raw  -1.18  20  -0.21  46  -0.67   66 -0.270 -0.070 +0.128 -0.047 -0.083 False
MSFT    7  1       cheap IV/HAR + |r| top20%    raw  -1.22   7  -0.52  15  -0.69   22 -0.182 -0.100 +0.062 -0.062 -0.102 False
MSFT    7  5                    cheap IV/HAR    raw  -0.96  21  -0.51  19  -0.72   40 -0.517 -0.234 +0.457 -0.109 -0.168 False
MSFT   30  1       cheap IV/HAR + |r| top20%    raw  -0.72   6  -0.75  13  -0.72   19 -0.093 -0.060 +0.043 -0.038 -0.054 False
MSFT   30  5               VIX backwardation hedged  -0.97   0  -0.71  13  -0.73   13 -0.248 -0.102 +0.097 -0.078 -0.106 False
MSFT    7  5               VIX backwardation hedged  -1.00   0  -0.79  13  -0.74   13 -0.409 -0.149 +0.137 -0.136 -0.172 False
MSFT   30  5 corr break, no earnings in hold hedged  -0.33  10  -0.98  22  -0.75   32 -0.189 -0.045 +0.119 -0.040 -0.062 False
MSFT   30 10                     VIX 5d jump hedged  -1.18  12  -0.48  11  -0.77   23 -0.295 -0.104 +0.113 -0.083 -0.113 False
MSFT    7  1                    rich IV/RV20    raw  -0.48 116  -1.06 166  -0.79  282 -0.183 -0.040 +0.176 -0.023 -0.054 False
MSFT    7 10                    rich IV/RV20    raw  -0.63  10  -0.91  23  -0.81   33 -0.641 -0.234 +0.475 -0.162 -0.222 False
MSFT   30  5                   cheap IV/RV20 hedged  -0.77  33  -0.75  30  -0.84   63 -0.193 -0.057 +0.159 -0.034 -0.054 False
MSFT   30  5            shock day |r| top10%    raw  -1.35  10  -0.62   9  -0.84   19 -0.293 -0.106 +0.233 -0.067 -0.094 False
MSFT    7  5     1-3 sessions after earnings    raw  -0.79   9  -0.87  10  -0.85   19 -0.566 -0.249 +0.428 -0.142 -0.199 False
MSFT    7 10                   cheap IV rank    raw  -0.62  31  -0.97  30  -0.85   61 -0.604 -0.264 +0.615 -0.124 -0.190 False
MSFT   30  5                    rich IV/RV20 hedged  -1.26  20  -0.64  46  -0.88   66 -0.218 -0.052 +0.116 -0.040 -0.064 False
MSFT   30  1       cheap IV/HAR + |r| top20% hedged  -0.76   6  -0.99  13  -0.88   19 -0.094 -0.058 +0.037 -0.041 -0.053 False
MSFT    7 10                     VIX 5d jump    raw  -1.19  12  -0.65  11  -0.88   23 -0.622 -0.292 +0.428 -0.186 -0.241 False
MSFT   30 10                     VIX 5d jump    raw  -1.39  12  -0.51  11  -0.90   23 -0.391 -0.191 +0.257 -0.121 -0.167 False
MSFT    7  5                    rich IV/RV20    raw  -1.05  19  -1.01  36  -0.91   55 -0.588 -0.135 +0.388 -0.116 -0.177 False
MSFT   30  5               VIX backwardation    raw  -0.88   0  -1.08  13  -0.91   13 -0.285 -0.130 +0.081 -0.103 -0.124 False
MSFT    7  1                    rich IV/RV20 hedged  -0.63 116  -1.17 166  -0.92  282 -0.191 -0.043 +0.163 -0.025 -0.055 False
MSFT   30  5     1-3 sessions after earnings    raw  -1.15   9  -0.98  10  -0.94   19 -0.286 -0.125 +0.088 -0.108 -0.135 False
MSFT   30 10                             all    raw  -1.36  75  -0.61  73  -0.95  148 -0.370 -0.152 +0.374 -0.064 -0.116 False
MSFT    7 10                     VIX 5d jump hedged  -0.87  12  -1.08  11  -0.98   23 -0.427 -0.130 +0.199 -0.120 -0.155 False
MSFT    7  5                     VIX 5d jump hedged  -1.32  23  -0.92  28  -1.02   51 -0.431 -0.136 +0.209 -0.108 -0.148 False
MSFT    7 10                             all    raw  -0.88  74  -1.18  69  -1.05  143 -0.607 -0.229 +0.623 -0.103 -0.174 False
MSFT   30  5                     VIX 5d jump    raw  -1.57  23  -0.78  28  -1.07   51 -0.289 -0.130 +0.100 -0.097 -0.129 False
MSFT   30 10                   cheap IV rank    raw  -0.97  28  -0.90  24  -1.10   52 -0.373 -0.178 +0.320 -0.098 -0.140 False
MSFT    7  1                     rich IV/HAR    raw  -0.62  33  -1.45 162  -1.11  195 -0.249 -0.043 +0.174 -0.037 -0.065 False
MSFT    7  1                     rich IV/HAR hedged  -0.72  33  -1.53 162  -1.18  195 -0.246 -0.042 +0.154 -0.039 -0.067 False
MSFT   30  5                     VIX 5d jump hedged  -1.70  23  -0.90  28  -1.28   51 -0.243 -0.091 +0.116 -0.075 -0.099 False
MSFT    7  1               corr break < -0.3    raw  -0.87  48  -1.63 104  -1.30  152 -0.220 -0.097 +0.153 -0.049 -0.080 False
MSFT    7  5                   cheap IV rank    raw  -0.87  75  -1.87  77  -1.31  152 -0.507 -0.224 +0.432 -0.109 -0.172 False
MSFT    7 10                   cheap IV rank hedged  -1.05  31  -1.59  30  -1.32   61 -0.399 -0.110 +0.201 -0.102 -0.129 False
MSFT    7  5                             all    raw  -1.20 150  -1.57 145  -1.39  295 -0.532 -0.199 +0.485 -0.088 -0.156 False
MSFT    7  1               corr break < -0.3 hedged  -1.15  48  -1.69 104  -1.43  152 -0.219 -0.096 +0.160 -0.052 -0.081 False
MSFT    7  5                     VIX 5d jump    raw  -1.16  23  -1.07  28  -1.44   51 -0.576 -0.272 +0.322 -0.175 -0.238 False
MSFT    7 10                             all hedged  -1.31  74  -1.60  69  -1.48  143 -0.376 -0.102 +0.243 -0.077 -0.113 False
MSFT   30 10                             all hedged  -2.17  75  -0.95  73  -1.51  148 -0.261 -0.075 +0.169 -0.054 -0.080 False
MSFT    7  1               VIX backwardation    raw  -1.38  17  -1.76  56  -1.52   73 -0.263 -0.120 +0.134 -0.079 -0.101 False
MSFT    7  1                    cheap IV/HAR    raw  -1.20 100  -1.83 114  -1.54  214 -0.193 -0.081 +0.127 -0.045 -0.073 False
MSFT    7  1               VIX backwardation hedged  -1.57  17  -1.81  56  -1.59   73 -0.267 -0.121 +0.168 -0.083 -0.104 False
MSFT   30 10                   cheap IV rank hedged  -1.67  28  -1.52  24  -1.61   52 -0.267 -0.110 +0.127 -0.093 -0.112 False
MSFT    7  1 corr break, no earnings in hold    raw  -0.87  48  -2.17 103  -1.63  151 -0.220 -0.097 +0.145 -0.056 -0.083 False
MSFT    7  1                    cheap IV/HAR hedged  -1.38 100  -1.87 114  -1.64  214 -0.191 -0.087 +0.117 -0.047 -0.075 False
MSFT    7  1            shock day |r| top10%    raw  -1.87  49  -1.55  57  -1.65  106 -0.228 -0.101 +0.133 -0.068 -0.096 False
MSFT    7  5                             all hedged  -1.43 150  -1.85 145  -1.66  295 -0.389 -0.107 +0.297 -0.067 -0.106 False
MSFT   30  5                   cheap IV rank    raw  -2.03  58  -1.49  43  -1.70  101 -0.260 -0.109 +0.138 -0.081 -0.105 False
MSFT    7  1 corr break, no earnings in hold hedged  -1.15  48  -2.19 103  -1.74  151 -0.220 -0.096 +0.158 -0.059 -0.083 False
MSFT    7  5                   cheap IV rank hedged  -1.37  75  -2.14  77  -1.77  152 -0.388 -0.131 +0.224 -0.091 -0.126 False
MSFT    7  1            shock day |r| top10% hedged  -2.08  49  -1.63  57  -1.78  106 -0.241 -0.102 +0.137 -0.073 -0.100 False
MSFT   30  1                    cheap IV/HAR    raw  -1.10  80  -2.62  82  -1.86  162 -0.097 -0.038 +0.038 -0.027 -0.039 False
MSFT   30  1                    cheap IV/HAR hedged  -1.28  80  -2.61  82  -1.97  162 -0.095 -0.038 +0.038 -0.027 -0.039 False
MSFT   30  1     1-3 sessions after earnings    raw  -2.71  36  -1.06  36  -1.98   72 -0.202 -0.064 +0.022 -0.068 -0.083 False
MSFT    7  1                     VIX 5d jump    raw  -2.51 123  -1.73 138  -2.01  261 -0.243 -0.100 +0.165 -0.060 -0.090 False
MSFT    7  1                     VIX 5d jump hedged  -2.46 123  -1.76 138  -2.02  261 -0.239 -0.096 +0.167 -0.060 -0.090 False
MSFT   30  1     1-3 sessions after earnings hedged  -2.73  36  -1.10  36  -2.03   72 -0.207 -0.062 +0.027 -0.068 -0.082 False
MSFT   30  5                   cheap IV rank hedged  -2.31  58  -1.83  43  -2.05  101 -0.234 -0.082 +0.095 -0.073 -0.090 False
MSFT    7  1                   cheap IV/RV20    raw  -1.71 145  -2.48 140  -2.13  285 -0.207 -0.095 +0.144 -0.056 -0.085 False
MSFT    7  1                   cheap IV/RV20 hedged  -1.64 145  -2.56 140  -2.14  285 -0.201 -0.097 +0.126 -0.055 -0.084 False
MSFT   30  1               VIX backwardation    raw  -1.82  17  -2.44  58  -2.15   75 -0.156 -0.060 +0.053 -0.060 -0.069 False
MSFT   30  5                             all    raw  -3.08 150  -1.34 148  -2.15  298 -0.249 -0.093 +0.156 -0.061 -0.091 False
MSFT   30  1                     rich IV/HAR    raw  -0.85  16  -2.96 226  -2.16  242 -0.102 -0.034 +0.042 -0.032 -0.046 False
MSFT   30  1               VIX backwardation hedged  -1.91  17  -2.41  58  -2.17   75 -0.161 -0.062 +0.047 -0.062 -0.072 False
MSFT   30  1                     rich IV/HAR hedged  -0.95  16  -3.10 226  -2.27  242 -0.097 -0.034 +0.038 -0.033 -0.046 False
MSFT   30  1               corr break < -0.3    raw  -2.32  48  -2.24 104  -2.27  152 -0.110 -0.049 +0.023 -0.044 -0.057 False
MSFT   30  1               corr break < -0.3 hedged  -2.24  48  -2.33 104  -2.28  152 -0.114 -0.048 +0.033 -0.044 -0.057 False
MSFT   30  5                             all hedged  -3.65 150  -1.75 148  -2.66  298 -0.215 -0.066 +0.122 -0.054 -0.075 False
MSFT   30  1            shock day |r| top10%    raw  -2.91  49  -2.39  58  -2.67  107 -0.173 -0.065 +0.032 -0.066 -0.079 False
MSFT   30  1            shock day |r| top10% hedged  -2.94  49  -2.44  58  -2.70  107 -0.175 -0.063 +0.024 -0.066 -0.078 False
MSFT   30  1 corr break, no earnings in hold hedged  -2.24  48  -3.33 103  -2.74  151 -0.115 -0.049 +0.029 -0.048 -0.058 False
MSFT   30  1 corr break, no earnings in hold    raw  -2.32  48  -3.28 103  -2.76  151 -0.111 -0.050 +0.022 -0.048 -0.058 False
MSFT   30  1                    rich IV/RV20    raw  -3.33 121  -3.40 229  -3.35  350 -0.129 -0.037 +0.023 -0.045 -0.057 False
MSFT   30  1                    rich IV/RV20 hedged  -3.47 121  -3.39 229  -3.42  350 -0.123 -0.036 +0.029 -0.046 -0.057 False
MSFT   30  1                     VIX 5d jump    raw  -4.34 123  -2.88 140  -3.67  263 -0.186 -0.060 +0.033 -0.066 -0.080 False
MSFT   30  1                     VIX 5d jump hedged  -4.45 123  -2.84 140  -3.71  263 -0.188 -0.061 +0.029 -0.067 -0.080 False
MSFT   30  1                   cheap IV/RV20    raw  -4.20 156  -3.30 149  -3.77  305 -0.121 -0.053 +0.037 -0.048 -0.059 False
MSFT   30  1                   cheap IV/RV20 hedged  -4.34 156  -3.42 149  -3.90  305 -0.127 -0.053 +0.033 -0.049 -0.060 False
MSFT    7  1                   cheap IV rank    raw  -3.70 432  -4.50 435  -4.10  867 -0.203 -0.087 +0.136 -0.055 -0.080 False
MSFT    7  1                             all    raw  -3.95 750  -4.71 743  -4.34 1493 -0.206 -0.077 +0.148 -0.047 -0.075 False
MSFT    7  1                   cheap IV rank hedged  -4.11 432  -4.91 435  -4.52  867 -0.199 -0.089 +0.117 -0.058 -0.082 False
MSFT    7  1                             all hedged  -4.29 750  -5.00 743  -4.65 1493 -0.203 -0.078 +0.136 -0.049 -0.076 False
MSFT   30  1                   cheap IV rank    raw  -6.37 285  -5.52 210  -5.52  495 -0.184 -0.053 +0.018 -0.064 -0.073 False
MSFT   30  1                   cheap IV rank hedged  -6.55 285  -5.42 210  -5.62  495 -0.182 -0.053 +0.024 -0.065 -0.074 False
MSFT   30  1                             all    raw -12.19 750  -8.85 745 -10.43 1495 -0.154 -0.051 +0.023 -0.057 -0.067 False
MSFT   30  1                             all hedged -12.52 750  -8.89 745 -10.61 1495 -0.157 -0.050 +0.028 -0.057 -0.067 False
```
