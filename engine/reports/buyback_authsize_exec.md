# Buyback authorization lead: execution realism + tails (2026-12-24)

Code `engine/experiments/buyback_authsize_exec.py`; raw `buyback_authsize_exec.txt`; rows `buyback_authsize_exec_rows.csv`.
Trades: new-program 8-K, authorization >= 5% of market cap, mcap >= $1B; buy the next session, sell same day, minus SPY over the same
times. 678 events, 541 with Polygon 1-minute bars (2017-01..2026-08). Net = minus 10 bp round trip (minute prices are trade prints, no spread).
Used Polygon 1-minute bars (`orb_news.bars_1m`, shared `bars1m/` store) instead of EODHD: same purpose, already wired, and it goes back to 2017.

## Verdict: the edge is in the opening auction. Take it with market-on-open / market-on-close orders, or not at all.
- **Official open -> close** (what MOO + MOC orders get): mean +51 bp, median +41, trimmed +49, without top 10 +31, t 3.5 (n 541).
  IS < 2021 mean +50 / median +56 / without top 10 +6; OOS 2021+ mean +52 / median +39 / without top 10 +24, t 2.9. Worst -1,684 bp.
- **Entry slippage vs the official open** (positive = paid more): 09:31 median 0 / mean +5 bp; first-5-minute VWAP median +4 / mean +14;
  09:35 median +15 / mean +29 (5-95%: -188..+312). Exit 15:55 vs official close median 0, 15:59 median +1. The exit side doesn't matter.
- **Entry at 09:35, exit 15:55:** mean +22, median +18, t 1.8; OOS mean +17, t 1.1, without top 10 -3. So by 09:35 the drift is mostly gone.
  Entry at 09:31: mean +48, median +52, t 3.4, about the same as the open. First-5-minute VWAP: mean +37, t 2.9.
- **By year** (official, median net bp): 2017 +47, 2018 +80, 2019 +94, 2020 -43, 2021 0, 2022 +60, 2023 +34, 2024 +39, 2025 +51, 2026 +60.
  At 09:35, 2023 and 2024 have negative medians.
- **By day dollar volume** (terciles): low $5-83M mean +62 / without top 5 +33; mid $83-284M +63 / +39; high > $284M +28 / -2.
  The edge sits in the small and mid names, where the 09:35 slippage is also biggest (median 18-23 bp vs 3 bp).
- Cost check: official-price nets already pay 10 bp; at a 30 bp round trip the OOS median would still be about +19.

## Forward paper log: 2026-Q4 qualifying filings (EDGAR full-text search, panel market cap as of 2026-09-30)
December: HRB 12-03 (32%), ASO 12-08 (34%), CIEN 12-10 (7.2%), TRMB 12-15 (18%), ONB 12-17 (7.1%). MORN 12-04 ($1B) has no panel
market cap; it probably qualifies (~8%). Oct-Nov: OLLI, BNY, THRM, LNN, OSW, AMP, MHK, DXPE, ARLO, CON, ARMK, BBWI, ESTC and more (see raw).
Paper-test these on the next session: MOO fill vs official open, MOC vs official close.

## By market cap (2026-12-25, `experiments/buyback_authsize_mcap.py`, raw `buyback_authsize_mcap.txt`)
Official open -> close, net 10 bp vs SPY, bp. 8 rows dropped: pre-2017 filings the exec script had mapped to 2017-01-04 (first 1m-bar day), n 533.

| market cap | n | median | mean | t | mean without top 5 | worst | OOS median (n) |
|---|---|---|---|---|---|---|---|
| $1-2B | 68 | -3.9 | +38.8 | 0.7 | -37.3 | -935 | -3.2 (50) |
| $2-5B | 137 | +85.9 | +116.7 | 3.4 | +74.9 | -1684 | +70.0 (96) |
| $5-10B | 115 | +40.8 | +39.2 | 1.3 | +10.6 | -1247 | +25.1 (83) |
| $10-50B | 163 | +37.0 | +29.3 | 1.3 | +9.2 | -1133 | +39.2 (122) |
| > $50B | 50 | -24.4 | -6.9 | -0.2 | -49.7 | -461 | +3.6 (37) |

The edge is concentrated in $2-5B (in-sample median +128, OOS +70). $5-50B is positive but weak (t 1.3); $1-2B and > $50B are nothing.
