# ISM new orders vs inventories and XLI (list 8 #6)

Script: `engine/experiments/ism_orders_inventories.py`. Output: `ism_orders_inventories.txt`; rows in `ism_orders_inventories_rows.csv`.

## Setup
- **Data:** 59 ISM manufacturing releases, 2021-02 to 2025-12, from DBnomics. These are current (revised) values, not first prints. DBnomics carries the sub-indexes only from 2021.
- **Trade:** enter XLI at the 10:05 bar open after the 10:00 release. Exit at that day's close (h0) or 5 or 20 sessions later. Also measured: XLI − SPY.
- **Signal:** the change in (new orders − inventories), "NO-INV". It is compared with the change in headline PMI and with holding XLI after every release. The two signals are nearly uncorrelated (+0.09).

## Results (sums in % across releases; IS 2021-23 / OOS 2024+)

| signal | XLI h5 sum (IS / OOS) | XLI h20 sum (IS / OOS) | rank corr with XLI h5 / h20 (IS / OOS) |
|---|---|---|---|
| all releases (hold XLI) | +26.6 (+20.0 / +6.6) | +68.9 (+23.5 / +45.4) | |
| NO-INV top third, n20 | +22.9 (+3.7 / +19.2) | +39.7 (+3.3 / +36.4) | |
| NO-INV, sign × XLI | +30.3 | +24.0 | +0.04 / +0.43 ; +0.00 / +0.30 |
| PMI, sign × XLI | −4.4 | −79.4 | +0.07 / −0.00 ; −0.25 / −0.03 |

- **Day of release (h0):** nothing. Every group's median is within ±0.3%.
- **XLI vs SPY:** the NO-INV top third shows no relative edge. At h20 the median is −0.62% and the IS sum is −6.4%.

## Verdict
**Refuted. Options were not priced.**
- NO-INV beats headline PMI, which is useless or contrarian here.
- But NO-INV's whole edge is OOS 2024-25: IS rank corr is about 0 at both horizons, and the IS top third adds only +3 to +4% over 10 releases.
- At 20 sessions the top third (+39.7 over 20) roughly matches holding XLI after every release (+68.9 over 59): no edge beyond plain beta.
- The sample is only 59 releases from revised data, too thin to trust an OOS-only pattern.

**What would change it:** ISM first-print history before 2021 (from ISM itself or ALFRED vintages), to test a 2010-20 IS period.
