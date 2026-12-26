# New ideas 2026-12-25, 66 and 67: blocked on data (2026-12-26)

**66 Analyst neglect (few analysts -> long): BLOCKED.** No analyst-coverage history on disk (EODHD has no estimates
coverage counts; SEC has none). Unblock: an estimates vendor with point-in-time analyst counts (IBES/Zacks/FactSet), or
a proxy such as options volume / institutional 13F holder counts (13F is on SEC, would need a full 13F fetch).

**67 Headcount growth (employees from 10-K) : BLOCKED.** `dei:EntityNumberOfEmployees` is not available as an XBRL frame
(SEC frames API returns 404 for it; employee count is mostly not tagged before 2024 human-capital rules, and only on the cover
of some filers). Unblock: per-company companyfacts for ~2000 universe CIKs (about 15 minutes at the SEC rate limit) and parse
the 10-K Item 1 text for older years. Partial result: none.

Script references: `engine/experiments/ideas100b/sec_fetch_extra.py` (frames fetch, 404 for the employee tag).
