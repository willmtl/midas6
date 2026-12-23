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
COST 15:50 NBBO, 1502 sessions; Sharpe annualized on h-session blocks (cash when off); pass (Sharpe >= 3 both halves): 0 of 168
  tk  dte  h                          signal    leg    sh1  n1    sh2  n2     sh    n    q10    q50    q90   mean   trim  pass
COST   30 10       cheap IV/HAR + |r| top20%    raw   0.58   1  -0.71   0   0.23    1 -0.373 -0.011 +0.901 +0.189 +0.065 False
COST    7  5       cheap IV/HAR + |r| top20% hedged   0.05   2    NaN   0   0.04    2 -0.299 +0.134 +0.252 +0.040 -0.002 False
COST   30 10                   cheap IV/RV20    raw   0.25  14  -0.96   9  -0.06   23 -0.418 -0.154 +0.555 -0.010 -0.084 False
COST    7  5               VIX backwardation hedged  -0.85   6  -0.21   7  -0.15   13 -0.476 -0.141 +0.401 -0.088 -0.140 False
COST   30 10                    cheap IV/HAR    raw  -0.00  10  -0.14   3  -0.15   13 -0.312 -0.144 +0.497 -0.008 -0.074 False
COST    7  1            earnings inside hold hedged  -0.33  12  -0.18   8  -0.26   20 -0.213 -0.104 +0.282 -0.034 -0.069 False
COST    7 10       cheap IV/HAR + |r| top20% hedged  -0.33   2    NaN   0  -0.26    2 -0.248 +0.018 +0.138 -0.031 -0.066 False
COST    7  1            earnings inside hold    raw  -0.32  12  -0.20   8  -0.26   20 -0.211 -0.100 +0.296 -0.036 -0.074 False
COST   30  5                    cheap IV/HAR    raw  -0.26  20  -0.75   7  -0.27   27 -0.210 -0.073 +0.181 -0.030 -0.053 False
COST   30  5       cheap IV/HAR + |r| top20% hedged   0.01   2  -0.71   0  -0.28    2 -0.152 -0.007 +0.117 -0.025 -0.048 False
COST   30  5       cheap IV/HAR + |r| top20%    raw  -0.17   2  -0.71   0  -0.31    2 -0.217 -0.021 +0.306 +0.003 -0.037 False
COST   30 10       cheap IV/HAR + |r| top20% hedged   0.58   1  -0.71   0  -0.32    1 -0.131 -0.014 +0.112 -0.013 -0.034 False
COST    7  5               VIX backwardation    raw  -0.60   6  -0.35   7  -0.33   13 -0.604 -0.318 +0.372 -0.167 -0.235 False
COST    7 10                    cheap IV/HAR    raw  -0.45   9  -0.16   2  -0.33   11 -0.596 -0.297 +0.511 -0.123 -0.194 False
COST    7 10                   cheap IV/RV20    raw  -0.03  14  -1.09   9  -0.35   23 -0.627 -0.290 +0.624 -0.106 -0.206 False
COST    7 10               VIX backwardation    raw  -0.22   3  -0.80   4  -0.38    7 -0.672 -0.242 +0.295 -0.197 -0.260 False
COST   30  1       cheap IV/HAR + |r| top20%    raw  -0.68   7  -0.26   2  -0.44    9 -0.119 -0.065 +0.129 -0.039 -0.062 False
COST    7 10       cheap IV/HAR + |r| top20%    raw  -0.58   2    NaN   0  -0.45    2 -0.576 -0.339 +0.530 -0.128 -0.377 False
COST    7  5       cheap IV/HAR + |r| top20%    raw  -0.58   2    NaN   0  -0.45    2 -0.452 -0.291 +0.753 +0.022 -0.117 False
COST    7  5     1-3 sessions after earnings hedged  -0.45   3  -0.29   5  -0.45    8 -0.401 -0.187 +0.158 -0.094 -0.145 False
COST   30  5               VIX backwardation    raw  -0.58   6  -0.48   8  -0.46   14 -0.290 -0.155 +0.173 -0.082 -0.121 False
COST   30  1       cheap IV/HAR + |r| top20% hedged  -0.81   7  -0.26   2  -0.48    9 -0.121 -0.062 +0.116 -0.042 -0.066 False
COST   30  5               VIX backwardation hedged  -0.91   6  -0.79   8  -0.51   14 -0.253 -0.123 +0.127 -0.088 -0.120 False
COST    7  5                    cheap IV/HAR    raw  -0.71  21   0.24   6  -0.54   27 -0.505 -0.180 +0.497 -0.059 -0.118 False
COST   30 10            shock day |r| top10%    raw  -0.44   5  -1.00   4  -0.57    9 -0.419 -0.178 +0.535 -0.055 -0.135 False
COST    7 10               VIX backwardation hedged  -0.58   3  -1.02   4  -0.60    7 -0.421 -0.134 +0.123 -0.146 -0.186 False
COST    7  1       cheap IV/HAR + |r| top20%    raw  -0.64  10  -0.71   1  -0.62   11 -0.212 -0.171 +0.074 -0.083 -0.134 False
COST    7  5                   cheap IV/RV20    raw  -0.46  32  -1.26  16  -0.63   48 -0.533 -0.222 +0.554 -0.090 -0.169 False
COST    7 10            shock day |r| top10%    raw  -0.54   5  -0.68   4  -0.64    9 -0.668 -0.260 +0.536 -0.144 -0.222 False
COST   30 10                     VIX 5d jump    raw  -0.59  16  -1.27   7  -0.64   23 -0.450 -0.220 +0.270 -0.139 -0.189 False
COST   30 10     1-3 sessions after earnings    raw  -0.54   1  -0.99   3  -0.66    4 -0.443 -0.270 +0.176 -0.181 -0.238 False
COST    7  1       cheap IV/HAR + |r| top20% hedged  -0.71  10  -0.71   1  -0.68   11 -0.208 -0.152 +0.035 -0.086 -0.134 False
COST   30 10                   cheap IV/RV20 hedged  -0.76  14  -0.62   9  -0.68   23 -0.320 -0.120 +0.172 -0.080 -0.115 False
COST    7 10 corr break, no earnings in hold    raw  -1.00   8  -0.42   6  -0.68   14 -0.651 -0.356 +0.296 -0.226 -0.306 False
COST    7 10     1-3 sessions after earnings    raw  -0.24   2  -0.91   3  -0.68    5 -0.673 -0.349 +0.234 -0.271 -0.348 False
COST    7 10     1-3 sessions after earnings hedged  -0.41   2  -0.97   3  -0.69    5 -0.370 -0.239 +0.042 -0.194 -0.228 False
COST   30 10               VIX backwardation    raw  -0.58   3  -1.05   4  -0.70    7 -0.440 -0.165 +0.066 -0.174 -0.198 False
COST   30 10 corr break, no earnings in hold    raw  -1.07   8  -0.55   8  -0.72   16 -0.387 -0.216 +0.177 -0.130 -0.188 False
COST    7  5            shock day |r| top10% hedged  -0.80  11  -1.43   7  -0.73   18 -0.434 -0.176 +0.226 -0.129 -0.178 False
COST    7  5     1-3 sessions after earnings    raw  -0.65   3  -1.03   5  -0.73    8 -0.480 -0.223 +0.347 -0.151 -0.208 False
COST    7 10            shock day |r| top10% hedged  -0.67   5  -0.95   4  -0.73    9 -0.416 -0.176 +0.162 -0.136 -0.176 False
COST   30 10     1-3 sessions after earnings hedged  -0.58   1  -1.01   3  -0.75    4 -0.300 -0.182 -0.008 -0.152 -0.174 False
COST    7 10                   cheap IV/RV20 hedged  -0.74  14  -0.89   9  -0.76   23 -0.406 -0.162 +0.214 -0.112 -0.162 False
COST   30 10               VIX backwardation hedged  -0.64   3  -1.10   4  -0.76    7 -0.314 -0.158 +0.115 -0.136 -0.166 False
COST   30 10               corr break < -0.3    raw  -1.13   8  -0.70  10  -0.77   18 -0.396 -0.215 +0.208 -0.135 -0.189 False
COST   30 10                    cheap IV/HAR hedged  -0.67  10  -1.00   3  -0.78   13 -0.223 -0.077 +0.129 -0.065 -0.080 False
COST    7 10                     rich IV/HAR hedged  -0.58   0  -1.24  13  -0.82   13 -0.496 -0.223 +0.263 -0.168 -0.217 False
COST    7 10               corr break < -0.3    raw  -1.04   8  -0.75   8  -0.82   16 -0.653 -0.356 +0.247 -0.243 -0.319 False
COST   30 10                   cheap IV rank    raw  -0.75  31  -0.46  15  -0.83   46 -0.408 -0.180 +0.343 -0.090 -0.152 False
COST   30 10            shock day |r| top10% hedged  -0.62   5  -0.95   4  -0.83    9 -0.303 -0.134 +0.154 -0.099 -0.127 False
COST    7 10                    cheap IV/HAR hedged  -0.80   9  -1.15   2  -0.86   11 -0.337 -0.154 +0.158 -0.131 -0.158 False
COST    7  5               corr break < -0.3    raw  -1.66  18  -0.42  22  -0.90   40 -0.501 -0.220 +0.351 -0.129 -0.192 False
COST    7 10                     rich IV/HAR    raw  -0.58   0  -1.45  13  -0.91   13 -0.657 -0.273 +0.228 -0.224 -0.281 False
COST    7  5            shock day |r| top10%    raw  -0.95  11  -1.12   7  -0.91   18 -0.546 -0.290 +0.400 -0.164 -0.227 False
COST    7 10                     VIX 5d jump    raw  -1.00  15  -1.39   7  -0.92   22 -0.665 -0.358 +0.323 -0.234 -0.298 False
COST    7 10                   cheap IV rank    raw  -0.97  33  -0.93  21  -0.93   54 -0.644 -0.288 +0.490 -0.152 -0.230 False
COST    7  5                    rich IV/RV20    raw  -0.77  21  -1.16  26  -0.95   47 -0.553 -0.194 +0.393 -0.119 -0.177 False
COST   30  5                    cheap IV/HAR hedged  -0.75  20  -1.43   7  -0.95   27 -0.170 -0.062 +0.088 -0.047 -0.063 False
COST   30 10                     rich IV/HAR hedged    NaN   0  -1.56  16  -0.96   16 -0.363 -0.147 +0.106 -0.126 -0.161 False
COST    7  5                     rich IV/HAR    raw  -0.58   4  -1.24  20  -0.98   24 -0.575 -0.202 +0.368 -0.146 -0.199 False
COST   30  5     1-3 sessions after earnings hedged  -0.86   4  -1.39   5  -0.99    9 -0.237 -0.135 +0.033 -0.115 -0.139 False
COST    7 10                     VIX 5d jump hedged  -1.24  15  -1.46   7  -1.01   22 -0.452 -0.212 +0.235 -0.166 -0.208 False
COST    7  5                     VIX 5d jump    raw  -1.21  28  -0.87  14  -1.04   42 -0.558 -0.242 +0.332 -0.165 -0.219 False
COST   30 10                     rich IV/HAR    raw    NaN   0  -1.71  16  -1.05   16 -0.454 -0.201 +0.237 -0.158 -0.195 False
COST   30  5                   cheap IV/RV20    raw  -0.80  28  -1.30  17  -1.08   45 -0.287 -0.121 +0.195 -0.074 -0.109 False
COST    7  5                     rich IV/HAR hedged  -0.88   4  -1.44  20  -1.08   24 -0.418 -0.153 +0.212 -0.145 -0.189 False
COST   30  1            earnings inside hold hedged  -1.08  12  -1.09   8  -1.08   20 -0.187 -0.080 +0.074 -0.070 -0.085 False
COST   30  1            earnings inside hold    raw  -1.03  12  -1.24   8  -1.12   20 -0.185 -0.080 +0.022 -0.073 -0.091 False
COST   30 10            earnings inside hold hedged  -1.09  11  -1.40   7  -1.12   18 -0.377 -0.184 +0.162 -0.152 -0.182 False
COST   30  5     1-3 sessions after earnings    raw  -0.88   4  -1.39   5  -1.12    9 -0.268 -0.142 +0.065 -0.126 -0.143 False
COST    7  5                    cheap IV/HAR hedged  -1.10  21  -1.52   6  -1.13   27 -0.314 -0.132 +0.205 -0.099 -0.126 False
COST    7  5            earnings inside hold hedged  -1.38  12  -0.97   7  -1.14   19 -0.501 -0.226 +0.207 -0.182 -0.217 False
COST    7 10            earnings inside hold    raw  -1.33   9  -1.32   7  -1.15   16 -0.712 -0.400 +0.140 -0.316 -0.381 False
COST    7  5            earnings inside hold    raw  -1.76  12  -0.92   7  -1.16   19 -0.596 -0.303 +0.221 -0.255 -0.304 False
COST   30  5            shock day |r| top10% hedged  -1.17  11  -1.56   7  -1.17   18 -0.236 -0.119 +0.090 -0.095 -0.117 False
COST    7 10            earnings inside hold hedged  -1.16   9  -1.22   7  -1.17   16 -0.461 -0.232 +0.200 -0.193 -0.230 False
COST   30 10                    rich IV/RV20    raw  -1.09   7  -1.18  12  -1.19   19 -0.468 -0.222 +0.169 -0.174 -0.211 False
COST    7  5 corr break, no earnings in hold    raw  -1.61  17  -0.78  20  -1.19   37 -0.500 -0.246 +0.345 -0.143 -0.209 False
COST    7 10                    rich IV/RV20    raw  -1.11   6  -1.29  13  -1.21   19 -0.647 -0.281 +0.222 -0.234 -0.291 False
COST   30  5                     rich IV/HAR    raw  -0.58   1  -1.94  34  -1.21   35 -0.272 -0.103 +0.124 -0.084 -0.117 False
COST   30 10                    rich IV/RV20 hedged  -0.89   7  -1.46  12  -1.21   19 -0.346 -0.119 +0.081 -0.120 -0.143 False
COST    7  5                   cheap IV/RV20 hedged  -1.16  32  -1.37  16  -1.23   48 -0.408 -0.165 +0.269 -0.116 -0.161 False
COST   30  5            shock day |r| top10%    raw  -1.14  11  -1.59   7  -1.23   18 -0.281 -0.136 +0.176 -0.106 -0.133 False
COST   30 10                             all    raw  -0.93  74  -1.82  48  -1.25  122 -0.406 -0.175 +0.358 -0.079 -0.138 False
COST    7  5                     VIX 5d jump hedged  -1.71  28  -1.08  14  -1.25   42 -0.370 -0.173 +0.164 -0.129 -0.174 False
COST    7 10                    rich IV/RV20 hedged  -0.75   6  -1.76  13  -1.26   19 -0.432 -0.200 +0.183 -0.169 -0.197 False
COST    7  5                    rich IV/RV20 hedged  -0.47  21  -2.35  26  -1.27   47 -0.407 -0.168 +0.190 -0.129 -0.170 False
COST   30 10                     VIX 5d jump hedged  -1.23  16  -1.26   7  -1.28   23 -0.305 -0.156 +0.152 -0.116 -0.145 False
COST    7 10                             all    raw  -1.08  69  -1.78  46  -1.30  115 -0.642 -0.270 +0.511 -0.136 -0.214 False
COST   30  5                     rich IV/HAR hedged  -0.58   1  -2.16  34  -1.33   35 -0.284 -0.095 +0.059 -0.089 -0.116 False
COST   30 10            earnings inside hold    raw  -1.13  11  -1.47   7  -1.35   18 -0.509 -0.291 +0.122 -0.218 -0.267 False
COST    7 10 corr break, no earnings in hold hedged  -1.44   8  -1.40   6  -1.36   14 -0.397 -0.193 +0.027 -0.182 -0.207 False
COST   30  5                     VIX 5d jump    raw  -1.72  28  -1.22  17  -1.36   45 -0.284 -0.147 +0.092 -0.113 -0.142 False
COST    7  5               corr break < -0.3 hedged  -2.04  18  -1.08  22  -1.37   40 -0.348 -0.150 +0.124 -0.127 -0.154 False
COST    7 10               corr break < -0.3 hedged  -1.50   8  -1.43   8  -1.38   16 -0.396 -0.182 +0.041 -0.175 -0.199 False
COST   30 10               corr break < -0.3 hedged  -1.49   8  -1.31  10  -1.40   18 -0.274 -0.137 +0.048 -0.122 -0.139 False
COST   30 10 corr break, no earnings in hold hedged  -1.49   8  -1.41   8  -1.41   16 -0.276 -0.141 +0.038 -0.129 -0.147 False
COST   30  5            earnings inside hold hedged  -1.57  12  -1.50   8  -1.44   20 -0.314 -0.165 +0.045 -0.139 -0.157 False
COST   30  5                    rich IV/RV20    raw  -1.51  17  -1.75  23  -1.47   40 -0.286 -0.114 +0.103 -0.108 -0.132 False
COST   30  5            earnings inside hold    raw  -1.73  12  -1.24   8  -1.50   20 -0.345 -0.195 +0.037 -0.172 -0.196 False
COST    7  5                   cheap IV rank    raw  -1.41  86  -1.54  59  -1.51  145 -0.540 -0.258 +0.443 -0.128 -0.196 False
COST   30  5                   cheap IV/RV20 hedged  -1.83  28  -1.39  17  -1.53   45 -0.248 -0.113 +0.086 -0.091 -0.115 False
COST   30  5                     VIX 5d jump hedged  -2.02  28  -1.19  17  -1.58   45 -0.252 -0.119 +0.048 -0.108 -0.134 False
COST    7  1               VIX backwardation hedged  -2.01  16  -1.53  38  -1.60   54 -0.240 -0.135 +0.131 -0.091 -0.118 False
COST    7  1               VIX backwardation    raw  -1.98  16  -1.59  38  -1.63   54 -0.252 -0.128 +0.113 -0.092 -0.118 False
COST   30  5               corr break < -0.3    raw  -2.17  18  -1.47  22  -1.67   40 -0.271 -0.137 +0.074 -0.112 -0.139 False
COST   30  5                    rich IV/RV20 hedged  -1.58  17  -2.06  23  -1.67   40 -0.285 -0.104 +0.027 -0.105 -0.124 False
COST    7  5 corr break, no earnings in hold hedged  -2.00  17  -1.62  20  -1.73   37 -0.350 -0.167 +0.085 -0.145 -0.171 False
COST   30  5 corr break, no earnings in hold    raw  -2.14  17  -1.24  20  -1.78   37 -0.272 -0.143 +0.077 -0.117 -0.145 False
COST    7 10                   cheap IV rank hedged  -1.98  33  -2.16  21  -1.99   54 -0.426 -0.201 +0.142 -0.163 -0.196 False
COST   30 10                   cheap IV rank hedged  -2.35  31  -1.65  15  -2.12   46 -0.325 -0.152 +0.075 -0.136 -0.156 False
COST   30  5 corr break, no earnings in hold hedged  -2.08  17  -2.18  20  -2.13   37 -0.254 -0.117 +0.016 -0.119 -0.133 False
COST    7  5                             all    raw  -1.99 149  -2.44  95  -2.14  244 -0.545 -0.237 +0.437 -0.123 -0.188 False
COST   30  5               corr break < -0.3 hedged  -2.07  18  -2.29  22  -2.16   40 -0.242 -0.111 +0.018 -0.113 -0.125 False
COST   30  1               VIX backwardation hedged  -1.97  16  -2.63  38  -2.24   54 -0.205 -0.106 +0.039 -0.094 -0.109 False
COST    7  1                     rich IV/HAR    raw  -0.11  20  -4.26 111  -2.24  131 -0.199 -0.076 +0.047 -0.076 -0.099 False
COST    7  1     1-3 sessions after earnings hedged  -2.64  36  -1.99  24  -2.27   60 -0.266 -0.166 -0.017 -0.131 -0.157 False
COST    7  1     1-3 sessions after earnings    raw  -2.47  36  -2.14  24  -2.28   60 -0.264 -0.166 -0.010 -0.131 -0.156 False
COST    7  1                     rich IV/HAR hedged  -0.19  20  -4.19 111  -2.28  131 -0.200 -0.074 +0.063 -0.076 -0.098 False
COST   30  1               VIX backwardation    raw  -1.97  16  -2.81  38  -2.33   54 -0.196 -0.102 +0.015 -0.095 -0.109 False
COST    7  1            shock day |r| top10%    raw  -2.05  67  -3.11  36  -2.38  103 -0.265 -0.130 +0.002 -0.112 -0.149 False
COST    7  1            shock day |r| top10% hedged  -2.14  67  -3.05  36  -2.43  103 -0.271 -0.135 -0.012 -0.114 -0.149 False
COST    7 10                             all hedged  -1.90  69  -3.34  46  -2.55  115 -0.415 -0.182 +0.215 -0.138 -0.176 False
COST   30  5                   cheap IV rank    raw  -2.56  65  -2.73  30  -2.58   95 -0.318 -0.165 +0.120 -0.123 -0.153 False
COST    7  5                   cheap IV rank hedged  -2.75  86  -3.17  59  -2.77  145 -0.404 -0.170 +0.159 -0.137 -0.173 False
COST   30 10                             all hedged  -2.50  74  -3.25  48  -2.79  122 -0.311 -0.124 +0.134 -0.103 -0.128 False
COST    7  5                             all hedged  -2.34 149  -4.15  95  -2.88  244 -0.404 -0.161 +0.219 -0.117 -0.160 False
COST    7  1                    cheap IV/HAR hedged  -3.03 111  -2.80  41  -2.92  152 -0.220 -0.106 +0.116 -0.082 -0.103 False
COST    7  1                   cheap IV/RV20 hedged  -2.75 158  -3.45  87  -2.99  245 -0.243 -0.122 +0.126 -0.083 -0.114 False
COST    7  1                   cheap IV/RV20    raw  -2.78 158  -3.56  87  -3.04  245 -0.249 -0.119 +0.119 -0.084 -0.115 False
COST    7  1                    cheap IV/HAR    raw  -3.30 111  -2.61  41  -3.04  152 -0.217 -0.107 +0.097 -0.083 -0.102 False
COST   30  1     1-3 sessions after earnings    raw  -3.15  36  -3.13  24  -3.08   60 -0.188 -0.099 -0.038 -0.110 -0.117 False
COST   30  1     1-3 sessions after earnings hedged  -3.19  36  -3.11  24  -3.09   60 -0.188 -0.102 -0.040 -0.111 -0.117 False
COST   30  5                   cheap IV rank hedged  -3.54  65  -3.05  30  -3.30   95 -0.298 -0.135 +0.046 -0.131 -0.146 False
COST   30  5                             all    raw  -3.33 150  -4.28  99  -3.39  249 -0.284 -0.132 +0.139 -0.094 -0.125 False
COST   30  1            shock day |r| top10%    raw  -3.29  67  -3.53  36  -3.39  103 -0.208 -0.090 -0.029 -0.093 -0.108 False
COST   30  1            shock day |r| top10% hedged  -3.38  67  -3.48  36  -3.42  103 -0.209 -0.091 -0.022 -0.094 -0.108 False
COST    7  1                    rich IV/RV20    raw  -2.76 111  -4.56 123  -3.53  234 -0.218 -0.091 +0.043 -0.088 -0.109 False
COST    7  1                    rich IV/RV20 hedged  -2.85 111  -4.67 123  -3.63  234 -0.217 -0.087 +0.045 -0.088 -0.108 False
COST    7  1               corr break < -0.3 hedged  -3.40  90  -4.26 109  -3.75  199 -0.230 -0.116 +0.070 -0.095 -0.116 False
COST    7  1               corr break < -0.3    raw  -3.64  90  -4.12 109  -3.80  199 -0.232 -0.118 +0.057 -0.097 -0.118 False
COST    7  1                     VIX 5d jump    raw  -4.00 124  -3.86  89  -3.93  213 -0.262 -0.124 +0.072 -0.109 -0.131 False
COST    7  1                     VIX 5d jump hedged  -4.06 124  -3.81  89  -3.94  213 -0.261 -0.128 +0.069 -0.109 -0.132 False
COST    7  1 corr break, no earnings in hold hedged  -3.41  89  -4.95 106  -4.08  195 -0.232 -0.118 +0.046 -0.101 -0.119 False
COST   30  1                    cheap IV/HAR    raw  -4.71 100  -3.23  37  -4.11  137 -0.124 -0.064 -0.002 -0.064 -0.071 False
COST    7  1 corr break, no earnings in hold    raw  -3.64  89  -4.83 106  -4.15  195 -0.232 -0.118 +0.052 -0.103 -0.121 False
COST   30  1                    cheap IV/HAR hedged  -4.88 100  -3.32  37  -4.24  137 -0.122 -0.068 -0.012 -0.065 -0.072 False
COST   30  1                    rich IV/RV20    raw  -3.37  73  -6.28 121  -4.52  194 -0.220 -0.077 -0.008 -0.096 -0.106 False
COST   30  1                    rich IV/RV20 hedged  -3.44  73  -6.35 121  -4.60  194 -0.218 -0.072 -0.018 -0.096 -0.107 False
COST   30  5                             all hedged  -4.14 150  -5.52  99  -4.60  249 -0.261 -0.111 +0.078 -0.097 -0.118 False
COST   30  1                     rich IV/HAR hedged  -0.58   1  -7.87 182  -4.67  183 -0.148 -0.070 -0.007 -0.078 -0.087 False
COST   30  1                     rich IV/HAR    raw  -0.58   1  -8.02 182  -4.75  183 -0.146 -0.069 -0.010 -0.078 -0.087 False
COST   30  1                   cheap IV/RV20    raw  -5.06 150  -5.03  83  -5.05  233 -0.186 -0.083 -0.006 -0.087 -0.099 False
COST   30  1                   cheap IV/RV20 hedged  -5.14 150  -4.93  83  -5.06  233 -0.186 -0.083 +0.002 -0.087 -0.099 False
COST   30  1 corr break, no earnings in hold    raw  -4.25  89  -6.47 106  -5.06  195 -0.211 -0.084 -0.023 -0.103 -0.111 False
COST   30  1               corr break < -0.3    raw  -4.25  90  -6.44 109  -5.06  199 -0.210 -0.083 -0.016 -0.101 -0.109 False
COST   30  1               corr break < -0.3 hedged  -4.29  90  -6.46 109  -5.09  199 -0.209 -0.089 -0.023 -0.101 -0.109 False
COST   30  1 corr break, no earnings in hold hedged  -4.29  89  -6.50 106  -5.09  195 -0.211 -0.089 -0.026 -0.103 -0.111 False
COST   30  1                     VIX 5d jump hedged  -5.12 124  -5.13  89  -5.12  213 -0.224 -0.098 -0.006 -0.105 -0.116 False
COST   30  1                     VIX 5d jump    raw  -5.11 124  -5.21  89  -5.15  213 -0.220 -0.100 -0.007 -0.105 -0.116 False
COST    7  1                   cheap IV rank    raw  -6.31 473  -8.67 332  -7.15  805 -0.250 -0.125 +0.072 -0.100 -0.126 False
COST    7  1                   cheap IV rank hedged  -6.32 473  -8.86 332  -7.23  805 -0.248 -0.123 +0.065 -0.100 -0.126 False
COST   30  1                   cheap IV rank    raw  -8.70 305  -8.03 148  -8.35  453 -0.257 -0.095 -0.019 -0.121 -0.130 False
COST   30  1                   cheap IV rank hedged  -8.76 305  -8.06 148  -8.40  453 -0.255 -0.097 -0.019 -0.121 -0.130 False
COST    7  1                             all    raw  -7.64 747 -11.03 500  -8.77 1247 -0.248 -0.116 +0.078 -0.093 -0.120 False
COST    7  1                             all hedged  -7.76 747 -11.12 500  -8.90 1247 -0.247 -0.114 +0.077 -0.094 -0.120 False
COST   30  1                             all    raw -14.69 748 -19.85 500 -16.32 1248 -0.212 -0.083 -0.010 -0.095 -0.105 False
COST   30  1                             all hedged -14.92 748 -19.70 500 -16.45 1248 -0.212 -0.083 -0.012 -0.095 -0.105 False
```
