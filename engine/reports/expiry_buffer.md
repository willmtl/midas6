```
Expiry-day buffer for wheel_live (RESEARCH_LOG TODO 2026-12-21 item 4): the bot decides ITM/OTM on the ~15:45 spot, so a short
put a few cents OTM then is left to expire and can be assigned at the 16:00 close. QQQ 5-min bars (Polygon, raw) 2020-03..2026:
spot at 15:45 = open of the 15:45 bar, close = close of the 15:55 bar. For a put whose strike is d% below the 15:45 spot,
P(close < strike) = P(15:45->16:00 return < -d). Per buffer b (treat within b% as ITM: roll / close): how often the rule acts
(spot within b) and how many assignments it still misses (strike more than b below, close below). Fridays and all sessions.
  deck-stack exec backend -- env PYTHONPATH=/app python engine/experiments/expiry_buffer.py
sessions 1711 (2020-03-02..2026-12-21)

all: n 1711, 15:45->16:00 return % quantiles
0.005   -1.159
0.010   -0.761
0.050   -0.418
0.250   -0.122
0.500    0.000
0.750    0.131
0.950    0.414
0.990    0.816
0.995    1.053
P(return < -d): d% 0.05: 0.386  0.1: 0.284  0.2: 0.162  0.3: 0.092  0.5: 0.035  1.0: 0.006
  2020-23: n 965, P<-0.1 0.327, P<-0.3 0.117, worst -4.55
  2024+: n 746, P<-0.1 0.228, P<-0.3 0.059, worst -1.51

Fridays: n 341, 15:45->16:00 return % quantiles
0.005   -1.188
0.010   -0.827
0.050   -0.389
0.250   -0.092
0.500    0.008
0.750    0.126
0.950    0.506
0.990    0.810
0.995    0.952
P(return < -d): d% 0.05: 0.337  0.1: 0.235  0.2: 0.135  0.3: 0.079  0.5: 0.032  1.0: 0.009
  2020-23: n 192, P<-0.1 0.276, P<-0.3 0.104, worst -1.27
  2024+: n 149, P<-0.1 0.181, P<-0.3 0.047, worst -1.51
```

## Strike-miss count (expiry_buffer_strikes.py)
```
Expiry-buffer strike-miss count (expiry_buffer.py follow-up): the live wheel's 7-day ~0.20-delta QQQ put, picked from the cached
16:15 EOD chain 5 sessions before each expiry (EOD is fine for strike choice only; delta = Black-Scholes at the mid's IV). On expiry
day, 15:45 spot = open of the 15:45 5-min bar, close = close of the 15:55 bar. Miss = spot > K*(1+b) at 15:45 (bot leaves it OTM)
but close < K (assigned). Also near-strike days (spot within b of K): how often a buffer rule would act. 2020-03+, IS/OOS split.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python engine/experiments/expiry_buffer_strikes.py
expiries 1332 (2020-03-13..2026-12-21); assigned (close < K) 197
| period | buffer b | expiries | near (K <= spot <= K(1+b)) | misses (spot > K(1+b), close < K) | assigned total |
|---|---|---|---|---|---|
| all | 0.0% | 1332 | 0 | 11 | 197 |
| all | 0.1% | 1332 | 11 | 8 | 197 |
| all | 0.3% | 1332 | 37 | 2 | 197 |
| all | 0.5% | 1332 | 61 | 0 | 197 |
| IS 2020-23 | 0.0% | 586 | 0 | 7 | 89 |
| IS 2020-23 | 0.1% | 586 | 4 | 5 | 89 |
| IS 2020-23 | 0.3% | 586 | 17 | 1 | 89 |
| IS 2020-23 | 0.5% | 586 | 29 | 0 | 89 |
| OOS 2024+ | 0.0% | 746 | 0 | 4 | 108 |
| OOS 2024+ | 0.1% | 746 | 7 | 3 | 108 |
| OOS 2024+ | 0.3% | 746 | 20 | 1 | 108 |
| OOS 2024+ | 0.5% | 746 | 32 | 0 | 108 |
misses at b=0 (15:45 spot above K, closed below): 2020-09-04 K 284.0 spot 284.04 close 283.47; 2022-04-22 K 327.0 spot 327.53 close 325.40; 2022-08-29 K 305.0 spot 306.09 close 304.41; 2022-09-21 K 284.0 spot 284.66 close 283.42; 2022-11-02 K 267.0 spot 267.62 close 265.66; 2022-12-29 K 267.0 spot 267.10 close 266.51; 2023-03-13 K 292.0 spot 292.52 close 290.72; 2024-01-31 K 417.0 spot 417.23 close 416.89; 2024-08-06 K 441.0 spot 442.81 close 439.60; 2025-05-23 K 510.0 spot 510.82 close 509.29; 2025-10-10 K 592.0 spot 592.72 close 589.49
```
