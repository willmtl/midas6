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
