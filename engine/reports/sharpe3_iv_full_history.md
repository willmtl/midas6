## Sharpe-3 round 22 follow-up: IV call-put spread on the full OOS history (2026-12-24) — refuted

Code: `backend/sharpe3_ivfetch.py` (month-end ThetaData greeks EOD, top 200 names, `backend/_iv_month/`) and `backend/sharpe3_iv.py` (monthly quintile long-short, writes `backend/_eq_iv.csv`). Round 22 had a lead: cp_spread IS 1.53 on only 66 days, corr p4 −0.05.
Data now: 65 month-ends: all 48 OOS months 2023-01..2026-12, all of 2022, and 2020-01..04 plus 2021-05. The 18 missing months (2020-05..2021-12 except 2021-05) are all IS and cannot change the OOS verdict. The fetch was stopped to free the shared ThetaData key. `sharpe3_ivfetch.py` no longer saves a month where fewer than 80% of names returned (the cause of the earlier empty months).

| Signal | S all | S IS | S OOS | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---|---|---|---|---|---|---|---|---|---|---|
| cp_spread (call IV − put IV, long high) | 0.26 | 0.92 | −0.01 | 5.23 | 4.24 | −0.42 | −0.37 | −0.70 | 1.08 | −0.24 |
| −skew | −0.59 | 0.43 | −1.02 | 0.89 | −1.74 | 0.35 | −3.04 | −0.19 | 0.11 | −1.20 |
| −IV premium (IV − RV) | 0.19 | 0.70 | −0.09 | 3.27 | 1.64 | −0.16 | 0.17 | −1.55 | 2.28 | −1.33 |

The IS Sharpe is just 2020 (4 months) and 2021 (1 month). On full OOS years cp_spread is negative in 3 of 4. No blend is needed: a stream with OOS ≈ 0 and corr ≈ 0 cannot raise p4's 2.53.

Verdict: refuted. The round-22 lead came from a small sample. Best result unchanged: p4 + .5 EY, OOS 2.62.
