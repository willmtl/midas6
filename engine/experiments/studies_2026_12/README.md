# Studies of late December 2026

Code and saved results behind `engine/reports/studies_2026-12-29.md`. One folder per study. Research only: nothing here is used by live code.

- Paths such as `/home/user/...` and `/data/studies/...` are where the scripts ran. Change them to your own folders before running.
- Inputs are not committed: free end-of-day option chains (`options-data/download.sh`), Yahoo prices, FRED series, SEC, GovInfo and Voteview files, and
  the trade lists built from them. The fetch scripts sit beside the studies.
- The account-size constant is rounded to $200,000 here. Saved results used a slightly different size, so whole-contract rows can move a little.
- Where a folder has no results file (9sig-crash-exits, spy-indicators, the lean scripts in morning-direction, parts of asymmetric-beta), the report's
  figures are from the study's last run and only the script was saved.
- `*.pkl` inputs are Python pickles written by the build scripts; do not load one from somewhere else.
