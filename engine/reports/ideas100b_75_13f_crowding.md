# Idea 75: hedge-fund 13F crowding

**Verdict: BLOCKED.** Idea 75: hedge-fund 13F crowding / herding.

- Needs quarterly 13F holdings for every filer, plus a list that tags which filers are hedge funds. Neither is on disk.
- Exact sources:
  - SEC "Form 13F data sets" (structured INFOTABLE/COVERPAGE TSV zips, 2013Q2+): https://www.sec.gov/dera/data/form-13f
    - About 45 quarterly zips of 50-100 MB each. Free, but a multi-hour single-thread download.
  - A hedge-fund manager classification, for example from ADV filings: SEC Form ADV bulk data (https://www.sec.gov/foia/docs/form-adv-archive-data), keyed on private-fund flags in Schedule D 7.B.
  - Lag: 45 days after quarter end, which is the 13F filing deadline.
- Not fetched: it does not meet the "free and quick" bar for this pass.

## Output

```

```
