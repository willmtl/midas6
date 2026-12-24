## Sharpe-3: tests waiting on ThetaData Pro (2026-12-24) — blocked

After round 30 and the IV full-history check, every lead the current data can test has failed out of sample. The best honest result is still p4 + .5 EY, OOS 2.62. The user chose to upgrade to ThetaData Pro (+$80/mo).
Re-checked 2026-12-24: `option_flat_file_eod` still returns PERMISSION_DENIED "requires a professional subscription, but you only have a STANDARD subscription".

Planned once Pro is active:
1. Cross-sectional option strategies on full daily chains for every optionable name, instead of the top 50-200 at month-ends: variance premium, skew, term structure, calendars. Partial results so far, at limited breadth: rounds 22 (IV signals, OOS ≈ 0), 24-26 (straddles, calendars, dispersion) and 30 (flow).
2. Trade-signed option flow (Lee-Ready on every trade) instead of the daily close-vs-mid proxy. Round 30's proxy streams were OOS −0.69..0.30.

Unblocks with: a Pro subscription on the same key. Then rerun the probe in this report and write the fetch with 8 concurrent requests.

### Update 2026-12-24: Pro active, but flat files have no history
After the upgrade, `option_flat_file_eod` works for recent days: 2026-12-22 has 1.95M rows (EOD OHLC plus closing quote per contract, 6,359 roots), fetched in ~21 s. Dates before 2026-12-17 return PERMISSION_DENIED "Your first access date is: 20261217 for flat files": flat-file access starts at the subscription date. So test 1 (full chains for every name) cannot use flat files for 2020-2026. Pro still allows 8 concurrent requests on the per-name endpoints (Standard: 4) and history back to 2012, so a broader per-name sample runs about 2× faster, nothing more. Test 2 (trade-signed flow) would still need per-name trade_quote (~60 s per name-day) for history. Flat files can feed it forward only (paper collection from 2026-12-17).
