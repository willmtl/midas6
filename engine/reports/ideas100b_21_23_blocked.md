# Ideas 21 and 23: blocked on data (2026-12-26)

**21 QQQ creations and redemptions (daily shares-outstanding flow) as a stack gate: BLOCKED.**
There is no daily QQQ shares-outstanding history on disk: none in engine/.cache, the ThetaData chains, EODHD fundamentals or FRED.
To unblock, get a daily QQQ shares-outstanding series for 2019-2026 from one of these sources:
- Invesco's daily holdings or fund-data files (the site keeps only recent history);
- EODHD fundamentals history (gives only a current snapshot; check whether the ETF endpoint has a history);
- Polygon / Massive ticker details with the `date=` parameter (one call per day, about 1,800 calls);
- archive.org snapshots of the Invesco page.
The test would be: a 5-day net redemption above X% of shares (known the next day) -> stack 50%, scored with the mixh.py gate().

**23 Bottom-up Nasdaq-100 earnings revisions/growth: BLOCKED.**
- engine/.cache/sec_xbrl/raw_frames has NetIncomeLoss frames only for CY2009Q1-4, 2012Q1, 2015Q1, 2018Q1, 2021Q1 and 2024Q1.
- companyfacts has 1 file.
- A quarterly aggregate for 2019-2026 needs every frame from CY2018Q1 to CY2026Q3. Better still, use companyfacts for the about 150 names ever in the Nasdaq-100, since companyfacts carries `filed` dates (no lookahead).
- Join that to membership from top100_pit.json.
- The SEC API is free (10 requests/s, needs a User-Agent), so the fetch is small. Do it as a separate fetch job into engine/.cache/sec_xbrl and publish it.
