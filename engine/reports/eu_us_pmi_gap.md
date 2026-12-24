# FEZ vs SPY on the Europe–US manufacturing survey gap (List 12 #71, 2026-12-24)

Script `engine/experiments/eu_us_pmi_gap.py`, raw `eu_us_pmi_gap.txt`. Run with `engine/experiments/run_in_project_container.sh`
(the backend container does not mount worktrees; caches go to the throwaway container's /tmp).
Data: EODHD economic calendar, EU 'HCOB Manufacturing PMI' and US 'ISM Manufacturing PMI', 2019-04..2026-11 (calendar starts
2019); FEZ, FXE, SPY daily bars.

**Signal**: on each ISM release day, gap = EU PMI − US ISM and its 3-release change. Long the pair in the top tercile, short in
the bottom. **Pair**: FEZ − FXE − SPY over 21 sessions (European equity beyond the euro), and raw FEZ − SPY.

**Result** (92 releases):
- IS 2019-23: long-short sum +0.3, median −0.64, without the top 10% −17.7, rank corr(gap change, next 21d pair) +0.03.
- OOS 2024+: sum −18.7, without the top 10% −28.0, rank corr −0.16.
- Raw FEZ − SPY pair is also negative without the top 10% in both halves.
- Caveat: EODHD's EU PMI reads 50.0 for several recent months (looks like a feed gap), so OOS uses some stale values.
- **Verdict: refuted** on the underlying pair; FEZ options not priced.
- Unblock/next: none; a cleaner PMI history (S&P Global) would not change a +0.03 IS rank correlation.
