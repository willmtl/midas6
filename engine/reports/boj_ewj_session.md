# EWJ in the US session after a Bank of Japan decision, DXJ as the yen-hedged comparison (2026-12-23)

Script `engine/experiments/boj_ewj_session.py`, full output `boj_ewj_session.txt`.
Dates: the 71 "Statement on Monetary Policy" days 2016-03..2026-10 from the BOJ archive
(https://www.boj.or.jp/en/mopo/mpmdeci/state_YYYY/index.htm). The decision is announced during the Tokyo session,
so the US session of the same date trades after the Tokyo close. Gap = prior US close -> US open (Tokyo's reaction plus the yen),
session = open -> close, next = close -> next close. Dividends are added back on ex-days. EWJ - DXJ approximates the yen leg.

| signed by the gap (>0 = continuation) | n | mean bp | median | t | IS 2016-23 | OOS 2024+ | ex top 10% |
|---|---|---|---|---|---|---|---|
| EWJ BOJ day session | 71 | -5.6 | -3.8 | -0.82 | -2.3 | -16.9 (n16) | -2.7 |
| EWJ BOJ day, close -> next close | 71 | +5.5 | -3.2 | +0.52 | +3.1 | +13.6 | -5.7 |
| EWJ BOJ big gap (>= p75 of other days) session | 22 | -25.2 | -19.8 | -1.70 | -11.7 | -70.9 (n5) | -10.2 |
| EWJ other days, big gap (placebo) | 672 | -0.8 | +1.8 | -0.26 | -2.2 | +1.8 | -0.1 |
| DXJ BOJ day session | 71 | +4.4 | +3.8 | +0.66 | +3.6 | +7.1 | +1.5 |
| yen leg (EWJ - DXJ) session x sign(yen gap) | 71 | +4.8 | +0.3 | +1.05 | +2.1 | +14.4 | +2.9 |

- BOJ days do not have bigger EWJ gaps (median |gap| 47 bp vs 50 bp on other days). The yen part is larger (39 bp vs 29 bp).
- The only cell near significance is the reversal after big BOJ gaps (-25 bp, t -1.7, n 22). Most of it is the 5 OOS days (-71 bp),
  and without the top 10% it falls to -10 bp. That is too small and too few to cover a debit spread on EWJ.
- DXJ does not reverse (BOJ big gap -3.9 bp), so whatever EWJ does in the session is mostly the yen, and it is not stable across halves.

Verdict: refuted on the ETF. No continuation or reversal that survives IS/OOS and the removal of the top days. No option chains fetched.
