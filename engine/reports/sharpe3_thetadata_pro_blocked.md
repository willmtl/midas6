## Sharpe-3: tests waiting on ThetaData Pro (2026-12-24) — blocked

After round 30 and the IV full-history check, every lead the current data can test has failed out of sample. The best honest result is still p4 + .5 EY, OOS 2.62. The user chose to upgrade to ThetaData Pro (+$80/mo).
Re-checked 2026-12-24: `option_flat_file_eod` still returns PERMISSION_DENIED "requires a professional subscription, but you only have a STANDARD subscription".

Planned once Pro is active:
1. Cross-sectional option strategies on full daily chains for every optionable name, instead of the top 50-200 at month-ends: variance premium, skew, term structure, calendars. Partial results so far, at limited breadth: rounds 22 (IV signals, OOS ≈ 0), 24-26 (straddles, calendars, dispersion) and 30 (flow).
2. Trade-signed option flow (Lee-Ready on every trade) instead of the daily close-vs-mid proxy. Round 30's proxy streams were OOS −0.69..0.30.

Unblocks with: a Pro subscription on the same key. Then rerun the probe in this report and write the fetch with 8 concurrent requests.
