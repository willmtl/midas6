## Sharpe-3 round 31: variance premium and term structure, top 200 stocks (2026-12-24) — interim, variance premium refuted

Code: `backend/sharpe3_ivfetch.py` (IV_STEP=5, IV_OUT=_iv_wk: every 5th trading day, top 200 by 60d median dollar volume, ThetaData greeks EOD, max_dte 100) and `backend/sharpe3_iv.py` (IV_DIR, IV_AGE; long/short quintiles, 10 bp per side, weights start 2 trading days after the quote day; p4 blend with k picked on IS over 0..2).
Signals: variance premium = long low (ATM 30d IV minus 21d realized vol); term structure = long steep (ATM IV at ~90 DTE minus ATM IV at ~30 DTE); also skew and call-minus-put IV spread.

### Monthly, full history (72 month-ends 2020-26, `_iv_month`, IV_AGE 35)
| signal | IS 2020-22 | OOS 2023+ | OOS without 10 best days | p4 + .5 z OOS |
|---|---|---|---|---|
| variance premium | 0.16 | −0.09 | −0.72 | 2.39 |
| skew (long flat) | −0.52 | −1.02 | −1.54 | 2.19 |
| call-minus-put spread | 0.12 | −0.01 | −0.57 | 2.35 |
p4 alone: IS 2.95, OOS 2.53 (2.10 without its 10 best OOS days). k picked on IS = 0 for all three. By year the variance premium is 2020 3.27, 2025 2.28, every other year between −1.55 and 0.17: two lucky years, no edge.
The monthly files have no ~90 DTE column, so the term structure is weekly-only.

### Weekly, partial (58 of ~315 days, 2025-11-20 .. 2026-12, IV_AGE 10), all OOS
variance premium −0.27, term structure −0.50, skew 1.08 (2025 −0.95, 2026 1.23), call-minus-put spread −0.20. No IS years yet, so no blend.

### Verdict so far
The variance premium is refuted on the monthly history and negative on the weekly sample. Term structure is negative on its first 13 months. Skew is positive on the weekly sample but −1.02 OOS monthly: not a lead until the weekly IS years are in.

### Data and access notes
- The shared Theta Terminal (v3, API-key login) answers every request with HTTP 478 "Invalid session ID ... more than one terminal is running": another login with the same key (an orphaned exec container or a Terminal on the user's machine) holds the session. `engine/theta_rest.py` routes all scripts through the Terminal; `THETA_DIRECT=1` falls back to a direct ThetaClient login.
- Direct-login fetch: ~2-6.5 min per weekly day. It died at 2025-11-20 (container gone, no watchdog line); relaunch was blocked by the session's permission check.
- Pro flat files start at the subscription date (20261217); `option_snapshot_trade` covers the last 7 days only. No full-chain history either way.

To finish: relaunch `THETA_DIRECT=1 IV_OUT=_iv_wk IV_STEP=5 IV_THREADS=8 python -W ignore -u sharpe3_ivfetch.py` (resumes), then `IV_DIR=_iv_wk IV_AGE=10 python sharpe3_iv.py`.
## Sharpe-3 round 31 final: weekly implied-volatility signals, full 2020-2026 sample (2026-12-25) — refuted

Fetch finished: `backend/_iv_wk`, 208 dates, top 200 stocks by dollar volume. Every 5th trading day from 2025-10 on, every 10th before
(thinned because of ThetaData session contention; signals are carried forward daily with a max age). Direct ThetaData login (THETA_DIRECT=1),
single fetcher enforced by a file lock, 25-minute stall watchdog. Test: `IV_DIR=_iv_wk IV_AGE=21|10 python sharpe3_iv.py` (long-short decile books, 25 bp).

Signal alone (IS 2020-03..2022 / OOS 2023+, no-10-best OOS), IV_AGE 21:

| signal | IS | OOS | no-10-best OOS | corr with p4 | p4 + .5 z OOS |
|---|---|---|---|---|---|
| call-put IV spread | -0.64 | 0.04 | -0.61 | 0.19 | 2.37 |
| put skew | -0.19 | 0.37 | -0.19 | 0.02 | 2.49 |
| IV premium over realized | 0.12 | 0.08 | -0.61 | 0.08 | 2.43 |
| term structure (far - near) | 0.53 | -0.27 | -0.95 | -0.12 | 2.45 |

Four-signal portfolio alone: IS 2.95 / OOS 2.53 / no-10-best 2.10. IS-picked weight is 0 for three signals; term gets 0.75 on IS (3.14) and
falls to OOS 2.38 / no-10-best 1.93. IV_AGE 10 is worse (call-put IS -0.96, term OOS -0.61; IV premium k .25 gives OOS 2.50 vs 2.53).
By year, no signal has a consistent sign (call-put 2023 +2.37 but 2021 -1.59, 2025 -1.75).

Verdict: refuted. None of the four option-implied cross-sectional signals is positive out of sample after removing the 10 best days, and
every blend lowers the four-signal portfolio out of sample. The interim skew lead (+1.08 on the partial weekly sample) did not survive the IS years.
