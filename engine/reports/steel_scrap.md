# List 11 #2: NUE/STLD on the steel vs scrap spread

Script: `engine/experiments/steel_scrap.py`; output `steel_scrap.txt`.

## Test
- CME HRC and busheling-scrap futures history is not on disk (CME DataMine is paid). The proxy is the BLS PPI log spread on FRED: WPU1017 (steel mill products) minus WPU1012 (iron & steel scrap), taken as a 3-month change.
- A month's value is used from the first session on or after the 20th of the following month. Shortcut: a fixed release lag, not the real release calendar.
- Monthly signal; hold equal-weight NUE+STLD for 21 sessions (adjusted closes). Bars start 2019, so there are 95 months.
- Long when the spread change is in the top third of all earlier months (past only, PPI history from 1947); short when it is in the bottom third.
- Control: the same rule on the steel PPI alone.
- FRED timed out from the container, so the series were curl'd and imported into `engine/.cache/fred/*_20261223.parquet`.

## Result (sum and median are % points per trade)
| rule | period | trades | sum | median | win | sum without top 10% of |trades| |
|---|---|---|---|---|---|---|
| margin | 2019 | 7 | +9.2 | +7.9 | 57% | +21.4 |
| margin | IS 2020-23 | 40 | +39.2 | -2.5 | 45% | **-71.0** |
| margin | OOS 2024+ | 21 | +16.3 | +0.5 | 52% | **-18.2** |
| steel only | IS 2020-23 | 45 | +94.8 | +2.0 | 56% | **-22.2** |
| steel only | OOS 2024+ | 31 | +100.1 | +2.9 | 58% | +32.9 |

- Margin signal: rank correlation with the forward return is about 0 (IS -0.06).
- Both totals come from a few large months: the 2020-21 steel squeeze.

## Verdict
**Refuted (margin).** The scrap leg adds nothing; without its top 10% of trades the margin rule loses both IS and OOS. Steel-PPI momentum alone is top-event driven IS. It is positive OOS without its top 10% of trades (+32.9), but the rank correlation is only +0.28 on 31 trades, which is not enough to price options.

## Would unblock a better test
- Daily CME HRC (HRC1!) and US busheling scrap futures from DataMine or Barchart, which give a daily spread instead of a monthly PPI.
- Pre-2019 NUE/STLD bars, for a longer IS window.
