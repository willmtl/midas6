# Ideas 76 and 77: faster egg-price and bird-flu triggers for Cal-Maine (2026-12-26). BLOCKED

Both ideas would bring the Cal-Maine (CALM) sleeve's entry earlier than the BLS egg price (FRED APU0000708111). The BLS series
is usable about 45 days after month-end. The CALM sleeve itself fails without margin on the rerun baseline; see
`ideas100c_00_baseline_rechecks.md`.

Tried on 2026-12-26 from Docker; nothing was fetched or saved:

- **76, USDA AMS daily wholesale egg price (Market News report 2848):**
  - The MARS API (`marsapi.ams.usda.gov`) returns 403 without a key.
  - `mymarketnews.ams.usda.gov/public_data` and the filerepo listing time out after 90 s, twice.
  - `ams_2848.pdf` downloads (248 KB), but it is only the current day's report, with no history.
- **77, HPAI detections in commercial table-egg layers (USDA APHIS):**
  - The aphis.usda.gov pages return 403 to scripts.
  - The public Tableau dashboard (`publicdashboards.dl.usda.gov`, `HPAI2022ConfirmedDetections`) CSV export of the default sheet
    covers only the last 4 months, and only backyard flocks.
  - The bootstrap config could not be parsed for the full table.

Missing pieces:
1. A free MARS API key (registration at mymarketnews.ams.usda.gov) to pull the daily national shell-egg history from 2020.
2. A full APHIS confirmed-detections history (date, flock type, birds affected). This would be a manual CSV download
   from the dashboard in a browser, saved into a new `engine/.cache/<dir>`.

With either one, the kill test is quick: in at least 4 of 6 egg-price episodes since 2015, does the new trigger fire earlier than the
BLS trigger? The harness `ideas100c/n_crypto.py` CALM block takes any gate series.
