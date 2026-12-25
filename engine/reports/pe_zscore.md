# P/E against each company's own past (z-score), S&P 500 (2026-12-25)

Scripts: `experiments/pe_zscore_fetch.py`, `experiments/pe_zscore.py` (12 s). z = (log P/E now - mean of its last 60 months) / sd, min 36 months.
TTM GAAP diluted EPS from SEC filings, used from the filing date, split-adjusted; Yahoo monthly prices; index membership as of each month.
2013-01 to 2026-11, quintiles, equal weight, no costs. A second z uses 4 x the median quarter, so a one-off gain or loss does not set the P/E.
Live list for every name: `engine/.cache/pe_z/latest_z.csv` (rerun both scripts to refresh; delete the cached JSON first).

## Verdict: useful description, no edge as a buy signal

| Hold 3 months | 2013+ | to 2019 | 2020+ |
|---|---|---|---|
| Cheapest fifth minus universe | -0.6%/yr (t -0.4) | +0.7% | -1.8% |
| Most expensive fifth minus universe | -0.6%/yr (t -0.4) | -0.9% | -0.3% |
| Cheapest minus most expensive | -0.5%/yr (t -0.2) | +0.6% | -1.5% |

- Same for holds of 1 / 6 / 12 months (|t| <= 0.2). Rank corr of z with next-12-month return +0.02 (t 0.8), the wrong sign.
- Long-only 3m: cheapest fifth +11.9%/yr, Sharpe 0.74, DD -29%; universe +13.5%, 0.93, -26%.
- 3- and 8-year windows, earnings yield (losses kept), one-off-proof z, within sector, plain P/E level: Q1 - Q5 all |t| <= 0.9.
- Splits by cause (earnings up or down, price up or down), z < -2, cheap on both measures: all |t| <= 0.7 over 2013+. z < -2 was +4.2%/yr to 2019, -3.5% after.
- Agrees with the sector P/E bottom study (log, 2026-12-08..13), whose edge was mostly survivorship.

## Limits

- Survivorship: 231 of 897 members since 2010 have no Yahoo data (mostly acquired or delisted). Direction of the bias unknown: takeovers and failures are both missing.
- Coverage of members with a z: 95 in 2013, 233 in 2014, 332 in 2020, 403 in 2026. SEC XBRL starts about 2009.
- GAAP EPS; loss-makers have no log P/E. Forward P/E (analyst estimates) not tested: EODHD rejects the key in this checkout's `.env`.
- A few names (XOM, GOOGL, DIS, ...) are stitched across SEC IDs by hand; others with short histories may be missing one.
