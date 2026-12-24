# Corn vs soybeans after opposite USDA ending-stock revisions (WASDE)

**Idea:** When a WASDE report revises US ending stocks of corn and soybeans in opposite directions, trade the spread: long the crop whose stocks were cut, short the one whose stocks were raised.

**Test:** `engine/experiments/wasde_corn_soy.py`, output in `wasde_corn_soy.txt`.
- Reports come from the ESMIS API (`esmis.nal.usda.gov/api/v1/release/findByPubId/3t945q76s?page=N`). The Cornell HTML pager ignores `?page=`.
- The revision is parsed from the txt report: this month's vs last month's projection for the current marketing year. Both numbers are printed in the same report, so the data is point-in-time.
- 125 reports were parsed (2010-2026); 104 have both revisions in the CORN/SOYB ETF era; 34 of them are opposite-sign.
- Instruments are the CORN and SOYB ETFs. The release is at 12:00 ET.
- **Reaction:** prior close → report-day close (this window includes the pre-release morning).
- **Drift:** report-day close → +5 and +20 sessions.

**Result (signed soy − corn, bp):**

| measure | n | mean | median | t | split |
|---|---|---|---|---|---|
| reaction | 34 | +65 | +57 | +2.5 | pre20 +80, IS 2020-23 +4 (median +29, n 10), OOS 2024+ +121 (n 6) |
| drift +5 | 34 | −50 | +1.5 | −1.7 | IS −144, OOS +51 |
| drift +20 | 34 | −95 | +10 | −1.7 | IS −109, OOS −108 (median −9) |

- corr(dc − ds, reaction) = +0.28 across all reports.
- corr(dc − ds, drift) is −0.24 at +5 and −0.08 at +20.

**Verdict:** refuted as a trade.
- Prices react in the expected direction on the report day, but that move is not catchable: the release comes at noon and the futures reprice within minutes.
- After the report-day close there is no continuation; if anything the move partly reverses (+5d t −1.7, IS-driven).
- n is small (IS n 10, OOS n 6).
- No options priced (CORN/SOYB options are illiquid anyway).
