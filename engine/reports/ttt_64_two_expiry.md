# ttt_64_two_expiry

Item 64, when does the two-expiry variance estimate add information beyond the first straddle (QQQ, SPY replication; 16:15
EOD chains; index proxy for the earnings version). One observation per week (last session): front = expiry closest to 7 DTE
(3-12), back = the next expiry at least 5 days later. ATM total variance w = IV(K=S)^2 * T, IV interpolated linearly in strike
between the OTM put just below and OTM call just above S. Forward variance f = (w2 - w1) / (T2 - T1); 'event' (excess front)
variance e = w1 - f * T1 (what the two-expiry method attributes to an event inside the front window). Target: realized
variance from the observation close to the front expiry close (sum of squared daily log returns). Model A: RV = a + b w1;
model B: + c e. OLS with White SE fitted per half (IS 2020-23, OOS 2024+): pass needs c same sign, |t| > 2 in both and q < 0.10.
Also out-of-sample: fit A and B on IS, MSE ratio B/A on OOS. Reliability splits: large |e|/w1 > 0.3 vs small (the weekly grid
  makes the back-front gap 7 days in 99% of weeks, so a gap split is degenerate), calendar
inverted (w2/T2 < w1/T1) vs normal.
  deck-stack exec backend -- env PYTHONPATH=/app THETADATA_API_KEY= python -u -W ignore engine/experiments/ttt_64_two_expiry.py
shortcut: index options carry no scheduled single-name event, so e is mostly term-structure noise plus macro events (CPI/FOMC
  weeks); the earnings version needs single-stock chains around announcements (not cached). Squared daily close-to-close
  returns are a noisy RV target (no intraday RV), which lowers power equally for A and B.

QQQ: weeks 362, front IV median 20.2%, e/w1 median 0.06 (q10 -0.42, q90 0.38), inverted calendars 57.7%, realized/implied front variance median 0.81
QQQ IS fit A: rv = -2.04e-04 + 1.25 w1 (t 3.3); B adds c = -0.28; OOS MSE B/A 1.016 (B worse out of sample)

SPY: weeks 363, front IV median 14.6%, e/w1 median 0.11 (q10 -0.37, q90 0.42), inverted calendars 63.1%, realized/implied front variance median 0.72
SPY IS fit A: rv = -9.38e-05 + 1.22 w1 (t 3.8); B adds c = -0.95; OOS MSE B/A 1.116 (B worse out of sample)


## Tests (coefficient on the two-expiry excess variance, White t per half; BH across all rows)

```
                                       test    m_is    t_is   m_oos   t_oos   m_all   t_all  n_all      q  pass
        QQQ all: coef on e (B: rv ~ w1 + e) -0.2783 -0.5217 -0.2338 -0.5315  -0.214 -0.5201    362   0.67 False
 QQQ |e|/w1>0.3: coef on e (B: rv ~ w1 + e)  -2.046  -1.824 -0.1561 -0.3895  -1.677  -1.713    129 0.2218 False
QQQ |e|/w1<=0.3: coef on e (B: rv ~ w1 + e) -0.6202  -1.659 -0.5804  -1.377 -0.6584  -1.909    233 0.2218 False
   QQQ inverted: coef on e (B: rv ~ w1 + e) -0.8158 -0.6893 -0.3302 -0.4516 -0.5854 -0.7029    209   0.67 False
     QQQ normal: coef on e (B: rv ~ w1 + e) 0.08698  0.2107  0.6364   1.053  0.1548  0.4043    153  0.686 False
        SPY all: coef on e (B: rv ~ w1 + e) -0.9491  -0.724   1.917   1.959 -0.6826 -0.6025    363   0.67 False
 SPY |e|/w1>0.3: coef on e (B: rv ~ w1 + e)  -2.158  -1.714  0.4621  0.6655  -1.777  -1.702    140 0.2218 False
SPY |e|/w1<=0.3: coef on e (B: rv ~ w1 + e)  -1.549 -0.8903 -0.9873    -1.3   -1.53  -1.073    223 0.5662 False
   SPY inverted: coef on e (B: rv ~ w1 + e)  -1.147 -0.6635   3.244   2.799 -0.8251 -0.5414    229   0.67 False
     SPY normal: coef on e (B: rv ~ w1 + e)  -0.744  -2.592  0.2787  0.8183 -0.6418  -2.292    134 0.2189 False
```

**Verdict:** no test passes (same sign, |t|>2 both halves, q<0.10).

