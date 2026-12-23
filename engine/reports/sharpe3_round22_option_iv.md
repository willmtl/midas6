# Sharpe-3 round 22 (2026-12-22): single-stock option IV signals refuted (interim, 30 OOS months)
- Data: ThetaData STANDARD tier, EOD greeks at each month-end (`option_history_greeks_eod`, expiration=*, one day per call, max_dte 50, strike_range 6). Universe: top 200 by 60-day median dollar volume, price > $5 (DB candles incl. delisted). Per (stock, month-end): the expiration with DTE nearest 30 in [14, 50]; ATM strike nearest the underlying. Code: `backend/sharpe3_ivfetch.py` → `backend/_iv_month/*.parquet` (one file per month, resumable, newest first); signals `backend/sharpe3_iv.py` → `_eq_iv.csv`.
- Fetch cost: about 7.5 s per call server-side; 4 threads hit the concurrency cap (no speedup, more give-ups), 2 threads about 2.5-4 months per hour; 190-198 of 200 names per month return usable chains.
- Signals: monthly quintile long/short, equal weight, 10 bp per side; weights start 2 trading days after the month-end (no look-ahead). cp_spread = call IV − put IV at the ATM strike (long high; Cremers-Weinbaum), skew = 25-delta put IV − ATM IV (long low; Xing-Zhang-Zhao), iv premium = ATM IV − 21-day realized vol (long low).
- Data covered when judged: Feb-Apr 2020 and Jun 2024-Dec 2026 (30 OOS months). Sharpe, not vol-scaled:

| signal | OOS (Jun 2024+) | 2024 | 2025 | 2026 | Feb-Apr 2020 (crash, ~60 days) |
|---|---|---|---|---|---|
| cp_spread | 0.28 | −0.03 | 1.08 | −0.24 | 5.23 |
| skew | −0.62 | −0.59 | 0.11 | −1.20 | 0.89 |
| iv premium | −0.04 | −2.02 | 2.28 | −1.33 | 3.27 |

- The 2020 numbers come from about 60 days of the crash and are not evidence. Out of sample, no signal comes near the 1.74 needed at zero correlation; for the full 2023+ OOS to reach 1.74, the 18 missing months would need Sharpe above 4. No IS window exists to pick a p4 weight, so no blend was run. Verdict: refuted. The fetch keeps running to fill 2023 to mid-2024 for the record.
- Best result is unchanged: p4 + .5 earnings yield, OOS 2.62.
