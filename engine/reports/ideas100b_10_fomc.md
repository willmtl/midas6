# New idea 10: post-FOMC afternoon put sale (2026-12-26)

**Verdict: REFUTED.** Selling after the statement collects less and earns less than selling the day before, and the
weekly book gets worse when the decision-week trade is moved to the decision day.
- Per event (55 decisions, same expiry, 0.20 delta, bid fills): decision-day credit median 44.8 bp vs 50.0 bp the day
  before; P&L to expiry median 41.3 vs 46.7 bp, p10 -50 vs -30 bp. The decision day is better in only 20% of events
  (IS median -6.3 bp, OOS -3.5 bp). Implied vol is already ~0.9 points lower by 15:50 on decision day: the premium
  crush happens before the sale.
- The non-FOMC Wednesday-vs-Tuesday control shows the same gap (-4.1 bp median, Wednesday better 25%): there is no
  FOMC-specific afternoon premium; the decision-day sale just has one less day of theta.
- Weekly book vs the Friday 7-DTE put (8.38% / 1.27 Sharpe / -9.25% DD, IS 2.03, OOS 0.47, -top5 1.14):
  A (decision-day sale to next week's Friday) 4.36% / 0.65 / -14.54%, OOS -0.20; B (decision-day sale to that Friday)
  5.35% / 0.81 / -12.33%, OOS -0.02. Both worse on every measure, in both halves. Not inconclusive, so no gates tried.

Method: `engine/experiments/ideas100b/n10_fomc.py`; QQQ chain_1550 15:50 quotes, 0.20-delta put by Black-Scholes delta,
sold at the bid, cash-secured, settled on the 16:00 expiry close; weekly returns booked in the week the trade ends, idle
days earn 0. Fed decision days from the EODHD calendar (engine/.cache/econ).

```
Fed decision days with a 15:50 chain: 56 (2020-01-29 .. 2026-12-09)
== FOMC: decision-day 15:50 sale vs prior-day 15:50 sale, same expiry (Friday of next week): n 55
  cred_f  bp: median   44.84 mean   49.35 p10    30.28 worst    23.82 | IS med   47.70 OOS med   44.31
  cred_p  bp: median   50.00 mean   53.21 p10    34.97 worst    21.99 | IS med   57.36 OOS med   46.73
  ret_f   bp: median   41.25 mean   13.93 p10   -50.29 worst  -606.70 | IS med   42.73 OOS med   35.94
  ret_p   bp: median   46.73 mean   14.51 p10   -30.26 worst  -521.55 | IS med   52.41 OOS med   38.55
  day_f   bp: median    4.59 mean    1.57 p10    -5.59 worst   -67.41 | IS med    5.11 OOS med    3.99
  day_p   bp: median    4.68 mean    1.55 p10    -3.03 worst   -52.16 | IS med    5.52 OOS med    3.87
  decision-day minus prior-day ret bp: median  -4.51 mean  -0.58 p10  -23.19 p90  17.59 | decision day better 20.0% | IS med  -6.26 OOS med  -3.53
  ATM-ish put IV change prior->decision day (0.20d put iv): median -0.94 vol pts; QQQ move median  0.38%
== control: non-FOMC Wednesday vs Tuesday, same rule: n 306
  cred_f  bp: median   42.84 mean   48.14 p10    29.51 worst     9.09 | IS med   48.38 OOS med   38.59
  cred_p  bp: median   46.49 mean   51.80 p10    32.64 worst     7.98 | IS med   50.68 OOS med   42.06
  ret_f   bp: median   38.49 mean    3.20 p10  -115.81 worst -1061.47 | IS med   41.09 OOS med   36.08
  ret_p   bp: median   42.51 mean    7.79 p10   -96.09 worst -1099.69 | IS med   47.05 OOS med   40.42
  day_f   bp: median    4.29 mean    0.38 p10   -12.87 worst  -117.94 | IS med    4.57 OOS med    4.01
  day_p   bp: median    4.25 mean    0.80 p10    -9.61 worst  -109.97 | IS med    4.72 OOS med    4.04
  decision-day minus prior-day ret bp: median  -4.07 mean  -4.59 p10  -26.09 p90   8.42 | decision day better 25.5% | IS med  -4.29 OOS med  -4.00
  ATM-ish put IV change prior->decision day (0.20d put iv): median -0.70 vol pts; QQQ move median  0.12%
== weekly book (Friday-to-Friday, bid fills)
base: Friday 0.20d put ~7 DTE                  CAGR   8.38 Shrp  1.27 DD   -9.25 | IS  2.03 OOS  0.47 | -top5wk  1.14 | worst wk  -7.31 | yrs 2020:2.0 2021:3.2 2022:0.9 2023:6.3 2024:0.2 2025:1.1 2026:0.2
A: FOMC week -> decision-day sale ~9 DTE (56 swaps) CAGR   4.36 Shrp  0.65 DD  -14.54 | IS  1.55 OOS -0.20 | -top5wk  0.53 | worst wk  -7.31 | yrs 2020:1.3 2021:3.9 2022:0.1 2023:9.9 2024:-0.2 2025:0.8 2026:-0.9
B: FOMC week -> decision-day sale to Friday (56 swaps) CAGR   5.35 Shrp  0.81 DD  -12.33 | IS  1.63 OOS -0.02 | -top5wk  0.69 | worst wk  -7.31 | yrs 2020:1.2 2021:2.8 2022:0.8 2023:7.6 2024:-0.3 2025:0.7 2026:-0.4
```
