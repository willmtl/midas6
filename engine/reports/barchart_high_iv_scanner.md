# Barchart "highest implied volatility" scanner (2026-12-24)

User: "anything worth doing with scanner like this" + https://www.barchart.com/options/highest-implied-volatility?orderBy=weightedImpliedVolatility&orderDir=asc

Page: the fetch returned HTTP 202 with no content (table built by JavaScript / anti-bot), so its exact columns and filters were not read. The screen ranks names by weighted implied volatility; no new run was made.

## Already covered by earlier tests

- Cross-section of single-stock IV, top 200 by dollar volume (Sharpe-3 round 22, `backend/sharpe3_iv.py`): IV minus 21-day realized vol, call-put IV spread and 25-delta skew as monthly quintile long/short. OOS Sharpe -0.04 / 0.28 / -0.62. Refuted.
- Selling premium on single names (single-stock wheels, puts only, IV/RV > 1.2 filter): none beats the QQQ wheel; highest IV vs realized loses least but stays negative. The wheel's return comes from timing the stock, not from overpriced options (call_edge.py).
- High IV rank on QQQ/VXN is already used (vol-rank triggers on the weekly wheel; high IVR better).
- Options on the 4% up-day swing trades (list 12, ideas 11-20): all refuted.
- Highest-IV single names are mostly pending binary events (earnings, FDA, mergers) and small caps: the 6%+ up-day and top-500 tests show edges outside the top 100 by dollar volume do not hold.

## Verdict

Nothing new to test. The one open use is IV as a tie-break score for the 4% up-day top-100 swing sleeve when slots are full (already in the TODO in RESEARCH_LOG: signal score for ranking when slots are full); it needs the month-end IV cache (`backend/_iv_month/`), not in this worktree.
