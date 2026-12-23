# Earnings moved across an expiry (new idea 4, docs/things_to_try.md item 32): blocked (2026-12-23)

Question: when a company confirms that its earnings date moved from one side of an option expiry to the other, how fast do the
two maturities reprice? This needs, for each move, the time the old date was public and the time the change was confirmed.

Data checked:
- EODHD `fundamentals Earnings::History` (`engine.data.earnings`, cache `engine/.cache/earnings/<tk>_eps_<day>`): one row per
  quarter with the final report date only. The cache holds two snapshots per ticker, both taken in Dec 2026 (`_202612`,
  `_20261222`), so no change can be seen.
- EODHD `calendar/earnings` (`backend/sharpe3_alt_fetch.py`, `engine/live/wheel_live.py`): also returns the final date, with no
  retrieval timestamp and no revision history. Not archived anywhere in the repo or the shared caches.
- No other earnings calendar snapshots on disk (searched the project, every worktree cache and `.data`).

Verdict: blocked; not tested, no numbers. To unblock:
1. Archive the EODHD `calendar/earnings` reply daily (all optionable names, next 90 days) with the retrieval time, from now on.
   After 2-3 quarters there are enough date changes to separate confirmed moves from vendor estimate corrections.
2. Or buy a point-in-time calendar history (e.g. Wall Street Horizon, which records revision timestamps).
Option side is ready: `engine.data.chain_eod` / `chain_5m` give both maturities around each confirmed change.
