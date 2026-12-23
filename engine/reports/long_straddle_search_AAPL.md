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
AAPL 15:50 NBBO, 1503 sessions; Sharpe annualized on h-session blocks (cash when off); pass (Sharpe >= 3 both halves): 0 of 168
  tk  dte  h                          signal    leg    sh1  n1    sh2  n2     sh    n    q10    q50    q90   mean   trim  pass
AAPL    7 10 corr break, no earnings in hold hedged   0.55   3   0.38   6   0.40    9 -0.312 +0.064 +0.463 +0.097 +0.038 False
AAPL   30 10 corr break, no earnings in hold hedged   0.31   3   0.55   6   0.39    9 -0.214 +0.057 +0.193 +0.033 +0.009 False
AAPL   30 10               corr break < -0.3 hedged   0.31   3   0.44   8   0.33   11 -0.213 +0.054 +0.204 +0.026 +0.004 False
AAPL   30  5                   cheap IV/RV20    raw   0.40  20  -0.19  19   0.26   39 -0.196 -0.039 +0.276 +0.010 -0.021 False
AAPL   30 10                   cheap IV/RV20 hedged   0.00   9   0.30  12   0.26   21 -0.167 +0.000 +0.166 +0.017 -0.019 False
AAPL    7  1 corr break, no earnings in hold    raw  -0.02  20   0.42  74   0.25   94 -0.167 -0.056 +0.239 +0.016 -0.032 False
AAPL    7 10               corr break < -0.3 hedged   0.55   3   0.00   8   0.19   11 -0.342 +0.033 +0.452 +0.060 +0.000 False
AAPL    7  5               VIX backwardation hedged  -0.36   6   0.50   9   0.18   15 -0.358 -0.063 +0.635 +0.120 -0.011 False
AAPL    7  1               corr break < -0.3    raw  -0.02  20   0.30  75   0.18   95 -0.167 -0.057 +0.236 +0.011 -0.036 False
AAPL   30 10                   cheap IV/RV20    raw  -0.05   9   0.29  12   0.15   21 -0.318 -0.122 +0.608 +0.031 -0.047 False
AAPL    7  1 corr break, no earnings in hold hedged  -0.44  20   0.37  74   0.14   94 -0.168 -0.060 +0.234 +0.008 -0.038 False
AAPL    7  5                     VIX 5d jump    raw  -0.60  28   0.26  18   0.10   46 -0.491 -0.159 +0.570 +0.000 -0.113 False
AAPL    7  5                   cheap IV/RV20    raw   0.18  16   0.09  19   0.10   35 -0.454 -0.137 +0.666 +0.001 -0.068 False
AAPL    7  5 corr break, no earnings in hold hedged   0.35   5  -0.01  12   0.09   17 -0.342 -0.065 +0.420 -0.000 -0.055 False
AAPL    7  1               VIX backwardation    raw  -1.57  17   0.56  38   0.08   55 -0.184 -0.058 +0.153 +0.009 -0.058 False
AAPL    7  1            shock day |r| top10% hedged  -0.01  39   0.20  35   0.08   74 -0.187 -0.079 +0.202 +0.005 -0.045 False
AAPL    7  1               corr break < -0.3 hedged  -0.44  20   0.26  75   0.07   95 -0.174 -0.060 +0.234 +0.004 -0.041 False
AAPL    7  5                     VIX 5d jump hedged  -0.95  28   0.43  18   0.07   46 -0.336 -0.098 +0.398 +0.006 -0.079 False
AAPL   30 10 corr break, no earnings in hold    raw   0.35   3  -0.66   6   0.05    9 -0.313 -0.105 +0.539 -0.002 -0.057 False
AAPL    7  1               VIX backwardation hedged  -1.63  17   0.52  38   0.05   55 -0.174 -0.062 +0.181 +0.005 -0.058 False
AAPL    7  1            shock day |r| top10%    raw  -0.23  39   0.30  35   0.02   74 -0.184 -0.076 +0.240 +0.001 -0.043 False
AAPL    7  5     1-3 sessions after earnings    raw  -0.71  10   0.40   7   0.02   17 -0.498 -0.255 +0.661 -0.023 -0.127 False
AAPL    7  5            shock day |r| top10% hedged  -0.08   9   0.14   7   0.01   16 -0.326 -0.068 +0.548 +0.033 -0.024 False
AAPL   30  5               VIX backwardation hedged  -0.65   6   0.07   9   0.01   15 -0.238 -0.060 +0.236 -0.021 -0.065 False
AAPL   30  5 corr break, no earnings in hold hedged   0.08   5  -0.15  12   0.00   17 -0.137 -0.015 +0.164 +0.005 -0.015 False
AAPL    7  5                     rich IV/HAR    raw  -0.24  11   0.24  33  -0.01   44 -0.475 -0.097 +0.543 +0.023 -0.093 False
AAPL   30 10               corr break < -0.3    raw   0.35   3  -0.60   8  -0.01   11 -0.327 -0.116 +0.503 -0.025 -0.074 False
AAPL    7 10                     VIX 5d jump hedged  -0.65  16   0.48   9  -0.03   25 -0.348 -0.072 +0.375 -0.010 -0.068 False
AAPL   30 10                   cheap IV rank    raw  -0.02  28  -0.06  12  -0.03   40 -0.365 -0.122 +0.549 -0.006 -0.059 False
AAPL   30 10            shock day |r| top10% hedged   0.05   4  -0.33   4  -0.05    8 -0.233 -0.035 +0.241 -0.023 -0.055 False
AAPL    7 10               VIX backwardation hedged   0.20   3  -0.06   4  -0.06    7 -0.323 -0.088 +0.501 -0.003 -0.062 False
AAPL   30  5            shock day |r| top10% hedged  -0.11   9  -0.01   7  -0.07   16 -0.192 -0.061 +0.221 -0.009 -0.043 False
AAPL   30  5               VIX backwardation    raw  -0.78   6   0.19   9  -0.08   15 -0.263 -0.065 +0.273 -0.002 -0.059 False
AAPL    7  5               corr break < -0.3 hedged   0.35   5  -0.19  14  -0.08   19 -0.348 -0.102 +0.398 -0.019 -0.070 False
AAPL    7  5                     rich IV/HAR hedged  -1.19  11   0.43  33  -0.08   44 -0.387 -0.096 +0.373 -0.001 -0.095 False
AAPL    7 10            shock day |r| top10% hedged  -0.20   4   0.01   4  -0.08    8 -0.383 -0.089 +0.334 -0.046 -0.092 False
AAPL   30  5                   cheap IV/RV20 hedged   0.27  20  -0.95  19  -0.09   39 -0.142 -0.025 +0.143 -0.006 -0.027 False
AAPL   30  5                     VIX 5d jump    raw  -0.96  28   0.37  18  -0.10   46 -0.239 -0.074 +0.183 -0.017 -0.072 False
AAPL   30 10                     VIX 5d jump    raw  -0.74  16   0.43   9  -0.11   25 -0.379 -0.093 +0.507 -0.015 -0.073 False
AAPL    7 10                     rich IV/HAR hedged  -0.95   6   0.28  19  -0.13   25 -0.366 -0.086 +0.350 -0.021 -0.089 False
AAPL   30  5               corr break < -0.3    raw   0.16   5  -0.70  14  -0.13   19 -0.220 -0.051 +0.198 -0.009 -0.047 False
AAPL    7  5     1-3 sessions after earnings hedged  -0.24  10   0.10   7  -0.14   17 -0.412 -0.178 +0.419 -0.034 -0.100 False
AAPL    7  5               VIX backwardation    raw  -0.55   6   0.25   9  -0.14   15 -0.519 -0.082 +0.595 +0.056 -0.078 False
AAPL   30 10                             all    raw  -0.66  75   0.17  49  -0.17  124 -0.369 -0.107 +0.475 -0.019 -0.073 False
AAPL   30  5 corr break, no earnings in hold    raw   0.16   5  -0.61  12  -0.17   17 -0.194 -0.042 +0.209 +0.003 -0.038 False
AAPL    7 10                   cheap IV rank    raw  -0.25  28  -0.01  15  -0.20   43 -0.587 -0.183 +0.754 -0.031 -0.111 False
AAPL   30 10     1-3 sessions after earnings    raw  -0.76   4   0.24   3  -0.20    7 -0.331 -0.185 +0.381 -0.055 -0.113 False
AAPL    7  1                    cheap IV/HAR hedged    NaN   0  -0.33   5  -0.21    5 -0.264 -0.054 +0.176 -0.042 -0.099 False
AAPL   30 10                    rich IV/RV20    raw  -0.31  17  -0.03  11  -0.22   28 -0.365 -0.107 +0.505 -0.018 -0.069 False
AAPL    7  5            shock day |r| top10%    raw  -0.14   9  -0.22   7  -0.23   16 -0.488 -0.192 +0.598 -0.039 -0.115 False
AAPL   30  5               corr break < -0.3 hedged   0.08   5  -0.50  14  -0.23   19 -0.167 -0.055 +0.162 -0.007 -0.026 False
AAPL   30 10               VIX backwardation hedged  -0.40   3  -0.77   4  -0.24    7 -0.238 -0.088 +0.205 -0.044 -0.088 False
AAPL    7 10                     VIX 5d jump    raw  -0.51  16   0.32   9  -0.26   25 -0.587 -0.129 +0.641 -0.044 -0.121 False
AAPL   30  5            shock day |r| top10%    raw  -0.35   9  -0.24   7  -0.26   16 -0.252 -0.104 +0.233 -0.038 -0.074 False
AAPL    7  1                    cheap IV/HAR    raw    NaN   0  -0.41   5  -0.26    5 -0.253 -0.048 +0.140 -0.048 -0.097 False
AAPL    7 10                   cheap IV/RV20    raw  -0.28   9  -0.41  10  -0.27   19 -0.560 -0.212 +0.631 -0.044 -0.140 False
AAPL    7  5                    rich IV/RV20    raw  -1.09  32   0.34  27  -0.28   59 -0.528 -0.116 +0.448 -0.050 -0.132 False
AAPL   30  5                    rich IV/RV20    raw  -0.66  36   0.29  21  -0.29   57 -0.225 -0.073 +0.213 -0.022 -0.064 False
AAPL   30 10               VIX backwardation    raw  -0.37   3  -0.30   4  -0.29    7 -0.373 -0.081 +0.293 -0.054 -0.099 False
AAPL    7 10               corr break < -0.3    raw   0.20   3  -0.75   8  -0.30   11 -0.592 -0.230 +0.594 -0.127 -0.207 False
AAPL   30 10                     rich IV/HAR    raw  -0.32  12  -0.38  16  -0.31   28 -0.390 -0.116 +0.499 -0.031 -0.078 False
AAPL    7 10     1-3 sessions after earnings    raw  -0.67   4   0.05   3  -0.32    7 -0.574 -0.290 +0.593 -0.086 -0.167 False
AAPL    7 10                   cheap IV/RV20 hedged   0.05   9  -1.03  10  -0.33   19 -0.302 -0.060 +0.202 -0.031 -0.082 False
AAPL   30  5                     rich IV/HAR    raw  -0.84  19  -0.37  34  -0.33   53 -0.225 -0.067 +0.149 -0.021 -0.070 False
AAPL   30  1       cheap IV/HAR + |r| top20%    raw    NaN   0  -0.53   5  -0.33    5 -0.109 -0.074 +0.079 -0.033 -0.077 False
AAPL   30 10                     VIX 5d jump hedged  -0.76  16   0.21   9  -0.34   25 -0.262 -0.073 +0.282 -0.036 -0.071 False
AAPL   30  1       cheap IV/HAR + |r| top20% hedged    NaN   0  -0.55   5  -0.35    5 -0.107 -0.075 +0.074 -0.035 -0.080 False
AAPL    7  1                     rich IV/HAR    raw  -2.05  65   0.11 156  -0.35  221 -0.192 -0.046 +0.125 -0.013 -0.060 False
AAPL    7 10               VIX backwardation    raw  -0.25   3  -0.41   4  -0.36    7 -0.570 -0.222 +0.589 -0.071 -0.127 False
AAPL    7 10 corr break, no earnings in hold    raw   0.20   3  -0.64   6  -0.37    9 -0.555 -0.225 +0.613 -0.100 -0.175 False
AAPL    7 10                     rich IV/HAR    raw   0.07   6  -0.63  19  -0.38   25 -0.623 -0.195 +0.667 -0.078 -0.142 False
AAPL    7 10                    rich IV/RV20    raw  -0.72  20  -0.14  10  -0.39   30 -0.607 -0.166 +0.608 -0.075 -0.144 False
AAPL   30 10     1-3 sessions after earnings hedged  -0.43   4  -0.74   3  -0.39    7 -0.293 -0.098 +0.218 -0.078 -0.107 False
AAPL   30  1                    cheap IV/HAR hedged    NaN   0  -0.61   7  -0.39    7 -0.106 -0.045 +0.070 -0.028 -0.057 False
AAPL    7  1       cheap IV/HAR + |r| top20% hedged    NaN   0  -0.62   4  -0.39    4 -0.279 -0.115 +0.117 -0.091 -0.184 False
AAPL   30  1                    cheap IV/HAR    raw    NaN   0  -0.62   7  -0.39    7 -0.109 -0.059 +0.070 -0.029 -0.057 False
AAPL    7  5                    rich IV/RV20 hedged  -1.19  32   0.10  27  -0.39   59 -0.406 -0.080 +0.299 -0.044 -0.105 False
AAPL   30  5     1-3 sessions after earnings    raw  -1.00  10  -0.01   7  -0.39   17 -0.241 -0.118 +0.196 -0.043 -0.090 False
AAPL   30 10                    rich IV/RV20 hedged  -0.80  17  -0.47  11  -0.40   28 -0.252 -0.076 +0.212 -0.045 -0.071 False
AAPL    7 10     1-3 sessions after earnings hedged  -0.60   4  -0.59   3  -0.41    7 -0.406 -0.154 +0.249 -0.094 -0.130 False
AAPL    7  1     1-3 sessions after earnings hedged   0.09  36  -1.54  24  -0.41   60 -0.177 -0.092 +0.103 -0.029 -0.076 False
AAPL    7 10                    rich IV/RV20 hedged  -0.80  20  -0.14  10  -0.42   30 -0.407 -0.087 +0.335 -0.060 -0.108 False
AAPL    7  5                    cheap IV/HAR hedged    NaN   0  -0.71   1  -0.45    1 -0.241 -0.048 +0.127 -0.060 -0.120 False
AAPL   30  5       cheap IV/HAR + |r| top20% hedged    NaN   0  -0.71   1  -0.45    1 -0.156 -0.136 +0.033 -0.079 -0.117 False
AAPL    7  5       cheap IV/HAR + |r| top20% hedged    NaN   0  -0.71   1  -0.45    1 -0.242 -0.142 +0.020 -0.120 -0.176 False
AAPL   30 10       cheap IV/HAR + |r| top20% hedged    NaN   0  -0.71   1  -0.45    1 -0.218 -0.181 -0.035 -0.143 -0.188 False
AAPL   30 10                    cheap IV/HAR hedged    NaN   0  -0.71   1  -0.45    1 -0.213 -0.153 -0.070 -0.145 -0.176 False
AAPL   30  5       cheap IV/HAR + |r| top20%    raw    NaN   0  -0.71   1  -0.45    1 -0.245 -0.190 -0.132 -0.189 -0.207 False
AAPL   30  5                    cheap IV/HAR hedged    NaN   0  -0.71   2  -0.45    2 -0.153 -0.120 +0.014 -0.088 -0.114 False
AAPL    7 10       cheap IV/HAR + |r| top20% hedged    NaN   0  -0.71   1  -0.45    1 -0.269 -0.225 -0.021 -0.168 -0.230 False
AAPL    7 10                    cheap IV/HAR hedged    NaN   0  -0.71   1  -0.45    1 -0.269 -0.225 -0.021 -0.168 -0.230 False
AAPL   30 10                    cheap IV/HAR    raw    NaN   0  -0.71   1  -0.45    1 -0.319 -0.265 -0.178 -0.256 -0.278 False
AAPL    7  5                    cheap IV/HAR    raw    NaN   0  -0.71   1  -0.45    1 -0.538 -0.426 -0.406 -0.459 -0.475 False
AAPL    7  5       cheap IV/HAR + |r| top20%    raw    NaN   0  -0.71   1  -0.45    1 -0.551 -0.443 -0.404 -0.468 -0.492 False
AAPL   30 10       cheap IV/HAR + |r| top20%    raw    NaN   0  -0.71   1  -0.45    1 -0.336 -0.276 -0.159 -0.253 -0.287 False
AAPL   30  5                    cheap IV/HAR    raw    NaN   0  -0.71   2  -0.45    2 -0.240 -0.163 -0.133 -0.179 -0.189 False
AAPL    7 10                    cheap IV/HAR    raw    NaN   0  -0.71   1  -0.45    1 -0.439 -0.330 -0.223 -0.333 -0.376 False
AAPL    7 10       cheap IV/HAR + |r| top20%    raw    NaN   0  -0.71   1  -0.45    1 -0.439 -0.330 -0.223 -0.333 -0.376 False
AAPL   30  5                     VIX 5d jump hedged  -1.43  28   0.24  18  -0.45   46 -0.212 -0.064 +0.154 -0.039 -0.071 False
AAPL   30  5     1-3 sessions after earnings hedged  -0.42  10  -0.81   7  -0.45   17 -0.245 -0.088 +0.134 -0.060 -0.086 False
AAPL    7  1       cheap IV/HAR + |r| top20%    raw    NaN   0  -0.72   4  -0.46    4 -0.272 -0.094 +0.075 -0.097 -0.172 False
AAPL   30 10            shock day |r| top10%    raw  -0.66   4  -0.99   4  -0.46    8 -0.383 -0.185 +0.199 -0.105 -0.163 False
AAPL    7  1                     rich IV/HAR hedged  -2.07  65  -0.08 156  -0.49  221 -0.178 -0.048 +0.130 -0.018 -0.060 False
AAPL   30  1               VIX backwardation hedged  -1.66  17  -0.16  38  -0.49   55 -0.116 -0.039 +0.118 -0.020 -0.043 False
AAPL   30  1            shock day |r| top10% hedged  -0.70  39  -0.27  35  -0.49   74 -0.089 -0.051 +0.115 -0.013 -0.030 False
AAPL   30  1            shock day |r| top10%    raw  -0.98  39  -0.06  35  -0.49   74 -0.097 -0.042 +0.131 -0.013 -0.030 False
AAPL    7  5                             all    raw  -1.25 150   0.14  99  -0.51  249 -0.484 -0.155 +0.535 -0.034 -0.113 False
AAPL   30  1               VIX backwardation    raw  -1.40  17  -0.28  38  -0.51   55 -0.118 -0.029 +0.078 -0.021 -0.044 False
AAPL    7  5                   cheap IV rank    raw  -0.69  76  -0.29  41  -0.52  117 -0.479 -0.170 +0.540 -0.036 -0.111 False
AAPL    7  5 corr break, no earnings in hold    raw  -0.29   5  -0.83  12  -0.54   17 -0.431 -0.176 +0.396 -0.037 -0.127 False
AAPL    7  1     1-3 sessions after earnings    raw  -0.17  36  -1.25  24  -0.55   60 -0.194 -0.085 +0.104 -0.035 -0.076 False
AAPL   30  5                   cheap IV rank    raw  -0.87  59  -0.04  21  -0.58   80 -0.226 -0.081 +0.224 -0.027 -0.063 False
AAPL    7  5               corr break < -0.3    raw  -0.29   5  -0.87  14  -0.59   19 -0.440 -0.184 +0.373 -0.052 -0.136 False
AAPL    7 10                             all    raw  -0.68  73  -0.14  48  -0.59  121 -0.592 -0.189 +0.681 -0.053 -0.132 False
AAPL   30 10                     rich IV/HAR hedged  -1.27  12  -0.30  16  -0.62   28 -0.246 -0.075 +0.202 -0.040 -0.079 False
AAPL    7 10            shock day |r| top10%    raw  -0.78   4  -1.04   4  -0.68    8 -0.566 -0.319 +0.291 -0.210 -0.272 False
AAPL   30 10            earnings inside hold    raw  -0.43  12  -1.21   8  -0.69   20 -0.459 -0.206 +0.380 -0.122 -0.162 False
AAPL   30  5                     rich IV/HAR hedged  -1.77  19  -0.45  34  -0.73   53 -0.212 -0.069 +0.147 -0.044 -0.072 False
AAPL    7 10                             all hedged  -1.73  73  -0.08  48  -0.75  121 -0.387 -0.092 +0.280 -0.053 -0.107 False
AAPL    7 10            earnings inside hold    raw  -0.76  12  -1.05   8  -0.77   20 -0.656 -0.282 +0.425 -0.202 -0.258 False
AAPL    7  5                   cheap IV/RV20 hedged  -0.40  16  -0.98  19  -0.78   35 -0.308 -0.079 +0.220 -0.050 -0.090 False
AAPL   30  5                             all    raw  -1.64 150  -0.09  99  -0.85  249 -0.225 -0.068 +0.196 -0.028 -0.065 False
AAPL   30  5                    rich IV/RV20 hedged  -1.33  36  -0.39  21  -0.86   57 -0.198 -0.065 +0.140 -0.041 -0.065 False
AAPL   30 10            earnings inside hold hedged  -0.80  12  -0.99   8  -0.86   20 -0.346 -0.101 +0.161 -0.099 -0.120 False
AAPL    7  5            earnings inside hold    raw  -0.95  12  -0.79   8  -0.88   20 -0.637 -0.260 +0.289 -0.189 -0.238 False
AAPL    7 10            earnings inside hold hedged  -0.95  12  -1.15   8  -0.94   20 -0.480 -0.148 +0.199 -0.149 -0.183 False
AAPL    7  5                             all hedged  -1.89 150  -0.43  99  -1.04  249 -0.352 -0.098 +0.278 -0.047 -0.099 False
AAPL   30 10                   cheap IV rank hedged  -1.27  28  -0.64  12  -1.04   40 -0.269 -0.080 +0.167 -0.064 -0.087 False
AAPL   30 10                             all hedged  -1.76  75  -0.13  49  -1.04  124 -0.255 -0.058 +0.174 -0.045 -0.074 False
AAPL    7  5            earnings inside hold hedged  -1.24  12  -0.93   8  -1.07   20 -0.533 -0.196 +0.257 -0.167 -0.199 False
AAPL   30  1 corr break, no earnings in hold hedged  -1.38  20  -1.24  74  -1.08   94 -0.081 -0.037 +0.059 -0.021 -0.034 False
AAPL    7 10                   cheap IV rank hedged  -1.13  28  -0.96  15  -1.09   43 -0.400 -0.118 +0.241 -0.090 -0.128 False
AAPL   30  5            earnings inside hold    raw  -0.85  12  -1.39   8  -1.11   20 -0.316 -0.162 +0.138 -0.121 -0.150 False
AAPL   30  1               corr break < -0.3 hedged  -1.38  20  -1.39  75  -1.16   95 -0.082 -0.038 +0.056 -0.023 -0.036 False
AAPL    7  1                     VIX 5d jump    raw  -2.01 122  -0.62  89  -1.17  211 -0.202 -0.070 +0.128 -0.039 -0.076 False
AAPL   30  5                   cheap IV rank hedged  -1.62  59  -0.88  21  -1.22   80 -0.198 -0.064 +0.113 -0.045 -0.062 False
AAPL   30  5            earnings inside hold hedged  -1.32  12  -1.18   8  -1.26   20 -0.305 -0.113 +0.071 -0.110 -0.125 False
AAPL    7  1                   cheap IV/RV20    raw  -0.71  80  -1.94  98  -1.27  178 -0.167 -0.065 +0.128 -0.032 -0.056 False
AAPL    7  1                     VIX 5d jump hedged  -2.14 122  -0.71  89  -1.29  211 -0.190 -0.073 +0.164 -0.041 -0.075 False
AAPL   30  1     1-3 sessions after earnings hedged  -0.83  36  -1.93  24  -1.30   60 -0.148 -0.052 +0.039 -0.041 -0.059 False
AAPL    7  1                   cheap IV/RV20 hedged  -0.72  80  -2.17  98  -1.37  178 -0.168 -0.068 +0.153 -0.032 -0.052 False
AAPL   30  1 corr break, no earnings in hold    raw  -1.47  20  -1.59  74  -1.38   94 -0.093 -0.041 +0.074 -0.025 -0.036 False
AAPL    7  1            earnings inside hold    raw  -1.43  12  -1.37   8  -1.38   20 -0.430 -0.266 +0.045 -0.209 -0.238 False
AAPL    7  1            earnings inside hold hedged  -1.41  12  -1.49   8  -1.43   20 -0.428 -0.249 +0.052 -0.206 -0.230 False
AAPL    7  1                    rich IV/RV20    raw  -2.94 165  -0.60 120  -1.45  285 -0.187 -0.055 +0.085 -0.038 -0.068 False
AAPL   30  1               corr break < -0.3    raw  -1.47  20  -1.73  75  -1.45   95 -0.096 -0.042 +0.071 -0.027 -0.038 False
AAPL    7  5                   cheap IV rank hedged  -1.34  76  -1.56  41  -1.47  117 -0.353 -0.120 +0.251 -0.076 -0.114 False
AAPL    7  1                    rich IV/RV20 hedged  -3.01 165  -0.71 120  -1.57  285 -0.188 -0.054 +0.083 -0.039 -0.066 False
AAPL   30  1            earnings inside hold    raw  -1.40  12  -1.87   8  -1.60   20 -0.233 -0.156 +0.036 -0.126 -0.135 False
AAPL   30  1     1-3 sessions after earnings    raw  -1.12  36  -2.19  24  -1.60   60 -0.142 -0.055 +0.016 -0.046 -0.060 False
AAPL   30  1            earnings inside hold hedged  -1.50  12  -1.78   8  -1.62   20 -0.233 -0.140 -0.003 -0.124 -0.132 False
AAPL    7  1                   cheap IV rank    raw  -1.59 414  -2.27 267  -1.87  681 -0.171 -0.078 +0.162 -0.029 -0.061 False
AAPL   30  5                             all hedged  -2.62 150  -0.99  99  -1.87  249 -0.195 -0.055 +0.121 -0.039 -0.061 False
AAPL    7  1                   cheap IV rank hedged  -1.57 414  -2.45 267  -1.91  681 -0.169 -0.074 +0.157 -0.029 -0.059 False
AAPL   30  1                   cheap IV/RV20 hedged  -0.63  89  -4.07 103  -2.19  192 -0.080 -0.032 +0.045 -0.025 -0.035 False
AAPL   30  1                   cheap IV/RV20    raw  -0.68  89  -4.02 103  -2.21  192 -0.085 -0.035 +0.042 -0.026 -0.036 False
AAPL    7  1                             all    raw  -2.63 748  -1.96 501  -2.29 1249 -0.172 -0.064 +0.147 -0.027 -0.058 False
AAPL    7  1                             all hedged  -2.41 748  -2.33 501  -2.36 1249 -0.171 -0.060 +0.149 -0.027 -0.058 False
AAPL   30  1                     VIX 5d jump hedged  -3.53 122  -1.61  89  -2.59  211 -0.105 -0.046 +0.045 -0.039 -0.052 False
AAPL   30  1                     VIX 5d jump    raw  -3.48 122  -1.71  89  -2.62  211 -0.110 -0.046 +0.035 -0.039 -0.051 False
AAPL   30  1                     rich IV/HAR hedged  -3.67  78  -2.36 172  -2.71  250 -0.095 -0.040 +0.029 -0.032 -0.044 False
AAPL   30  1                     rich IV/HAR    raw  -3.78  78  -2.43 172  -2.79  250 -0.097 -0.040 +0.024 -0.032 -0.044 False
AAPL   30  1                   cheap IV rank hedged  -4.22 296  -2.88 121  -3.69  417 -0.092 -0.038 +0.039 -0.029 -0.040 False
AAPL   30  1                   cheap IV rank    raw  -4.17 296  -3.37 121  -3.87  417 -0.093 -0.041 +0.041 -0.031 -0.042 False
AAPL   30  1                    rich IV/RV20 hedged  -4.03 174  -3.95 103  -4.00  277 -0.095 -0.040 +0.021 -0.038 -0.045 False
AAPL   30  1                    rich IV/RV20    raw  -4.09 174  -4.01 103  -4.06  277 -0.096 -0.039 +0.025 -0.038 -0.045 False
AAPL   30  1                             all hedged  -7.70 748  -6.62 501  -7.19 1249 -0.094 -0.038 +0.036 -0.032 -0.042 False
AAPL   30  1                             all    raw  -7.73 748  -6.92 501  -7.37 1249 -0.095 -0.039 +0.035 -0.032 -0.042 False
```
